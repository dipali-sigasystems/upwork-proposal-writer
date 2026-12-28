
import asyncio
import math
from uuid import UUID
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.job import Job
from app.models.profile import Profile
from app.models.project import Project
from app.models.proposal import Proposal
from app.models.enums import ProposalTone

from app.repositories.proposal_repository import ProposalRepository

from app.services.embedding_service import calculate_cosine_similarity
from app.services.evaluation.requirements import extract_tech_skills
from app.services.llm_client import chat_complete

from app.services.proposal_generation.generator import generate_proposal
from app.services.proposal_generation.prompts import (
    build_proposal_improvement_prompt,
)
from app.services.proposal_generation.quality_evaluator import (
    evaluate_proposal,
    QUALITY_THRESHOLD,
)


class ProposalService:
    """Handles proposal CRUD, generation, and improvement."""

    MAX_PROJECTS = 3

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = ProposalRepository(db)

    # -----------------------------------------------------
    # DATA PREPARATION
    # -----------------------------------------------------

    @staticmethod
    def _profile_to_dict(profile: Profile) -> dict[str, Any]:
        return {
            "name": profile.name,
            "title": profile.title,
            "overview": profile.overview,
            "hourly_rate": profile.hourly_rate,
            "experience_level": profile.experience_level,
            "category": profile.category,
            "location": profile.location,
            "availability_status": profile.availability_status,
            "job_success_score": profile.job_success_score,
            "total_earnings": profile.total_earnings,
            "total_jobs": profile.total_jobs,
            "total_hours": profile.total_hours,
            "currency": profile.currency,
            "additional_information": profile.additional_information,
            "skills": [
                {
                    "name": skill.name,
                    "category": skill.category,
                    "description": skill.description,
                }
                for skill in profile.skills
            ],
        }

    @staticmethod
    def _project_to_dict(project: Project) -> dict[str, Any]:
        return {
            "title": project.title,
            "role": project.role,
            "description": project.project_description,
            "live_url": project.live_url,
            "skills": [
                {
                    "name": skill.name,
                    "category": skill.category,
                }
                for skill in project.skills
            ],
        }

    @staticmethod
    def _job_to_dict(job: Job) -> dict[str, Any]:
        return {
            "title": job.title,
            "description": job.description,
            "budget_min": job.budget_min,
            "budget_max": job.budget_max,
            "hourly_rate_min": job.hourly_rate_min,
            "hourly_rate_max": job.hourly_rate_max,
            "experience_level": job.experience_level,
            "project_duration": job.project_duration,
            "category": job.category,
        }

    # -----------------------------------------------------
    # PROJECT MATCHING AND SELECTION
    # -----------------------------------------------------

    @staticmethod
    def _select_top_projects(
        job: Job,
        projects: list[Project],
        top_k: int = 3,
    ) -> list[Project]:

        if not projects:
            return []

        if job.embedding is None:
            raise ValueError(
                "Job embedding not found. Generate the job embedding first."
            )

        required_skills = {
            str(skill).strip().lower()
            for skill in extract_tech_skills(job.description or "")
            if str(skill).strip()
        }

        ranked_projects = []

        for project in projects:
            if project.embedding is None:
                continue

            semantic_similarity = calculate_cosine_similarity(
                list(job.embedding),
                list(project.embedding),
            )

            semantic_similarity = max(
                0.0,
                min(1.0, float(semantic_similarity)),
            )

            project_skills = {
                str(skill.name).strip().lower()
                for skill in (project.skills or [])
                if getattr(skill, "name", None)
            }

            matched_skills = required_skills.intersection(
                project_skills
            )

            if required_skills:
                skill_score = (
                    len(matched_skills) / len(required_skills)
                )

                final_score = (
                    semantic_similarity * 0.60
                    + skill_score * 0.40
                )
            else:
                final_score = semantic_similarity

            final_score = round(final_score * 100, 2)

            if not math.isfinite(final_score):
                continue

            ranked_projects.append((project, final_score))

        ranked_projects.sort(
            key=lambda item: item[1],
            reverse=True,
        )

        return [
            project
            for project, score in ranked_projects[:top_k]
        ]

    # -----------------------------------------------------
    # PROPOSAL GENERATION
    # -----------------------------------------------------

    async def generate_and_save_proposal(
        self,
        job_id: UUID,
        profile_id: UUID,
        tone: ProposalTone = ProposalTone.PROFESSIONAL,
        evaluation_data: dict | None = None,
        additional_instructions: str | None = None,
    ) -> Proposal:

        job_result = await self.db.execute(
            select(Job).where(Job.id == job_id)
        )

        job = job_result.scalar_one_or_none()

        if not job:
            raise ValueError("Job not found.")

        profile_result = await self.db.execute(
            select(Profile)
            .options(
                selectinload(Profile.skills),
                selectinload(Profile.projects).selectinload(
                    Project.skills
                ),
            )
            .where(Profile.id == profile_id)
        )

        profile = profile_result.scalar_one_or_none()

        if not profile:
            raise ValueError("Freelancer profile not found.")

        if not profile.is_active:
            raise ValueError("Freelancer profile is inactive.")

        job_data = self._job_to_dict(job)
        profile_data = self._profile_to_dict(profile)

        selected_projects = self._select_top_projects(
            job=job,
            projects=list(profile.projects),
            top_k=self.MAX_PROJECTS,
        )

        projects_data = [
            self._project_to_dict(project)
            for project in selected_projects
        ]

        result = await generate_proposal(
            job_data=job_data,
            profile_data=profile_data,
            projects_data=projects_data,
            evaluation_data=evaluation_data,
            tone=tone.value,
            additional_instructions=additional_instructions,
        )

        if not result.get("content"):
            raise ValueError(
                result.get("error") or "Proposal generation failed."
            )

        version_result = await self.db.execute(
            select(func.max(Proposal.version)).where(
                Proposal.job_id == job_id
            )
        )

        latest_version = version_result.scalar_one_or_none() or 0

        proposal_data = {
            "job_id": job_id,
            "profile_id": profile_id,
            "version": latest_version + 1,
            "content": result["content"],
            "tone": tone,
            "ai_model": result.get("model_used"),
            "prompt_version": "v1",
            "quality_score": result.get("quality_score"),
            "generation_parameters": {
                "attempts": result.get("attempts"),
                "is_acceptable": result.get("is_acceptable"),
                "quality_evaluation": result.get(
                    "quality_evaluation"
                ),
                "selected_project_count": len(selected_projects),
                "error": result.get("error"),
            },
            "projects": selected_projects,
        }

        return await self.repository.create(proposal_data)

    # -----------------------------------------------------
    # IMPROVE EXISTING PROPOSAL
    # -----------------------------------------------------

    async def improve_proposal(
        self,
        proposal_id: UUID,
    ) -> Proposal:
        """
        Improve an existing proposal using its quality feedback.

        The original proposal remains unchanged.
        The improved proposal is saved as a new version.
        """

        # 1. Fetch the original proposal.
        original = await self.repository.get_by_id(proposal_id)

        if not original:
            raise ValueError("Proposal not found.")

        # 2. Fetch the associated job.
        job_result = await self.db.execute(
            select(Job).where(Job.id == original.job_id)
        )

        job = job_result.scalar_one_or_none()

        if not job:
            raise ValueError("Associated job not found.")

        # 3. Fetch the freelancer profile.
        profile_result = await self.db.execute(
            select(Profile)
            .options(selectinload(Profile.skills))
            .where(Profile.id == original.profile_id)
        )

        profile = profile_result.scalar_one_or_none()

        if not profile:
            raise ValueError("Associated freelancer profile not found.")

        # 4. Fetch the original proposal's selected projects.
        original_project_ids = [
            project.id for project in (original.projects or [])
        ]

        selected_projects = []

        if original_project_ids:
            projects_result = await self.db.execute(
                select(Project)
                .where(Project.id.in_(original_project_ids))
                .options(selectinload(Project.skills))
            )

            project_map = {
                project.id: project
                for project in projects_result.scalars().all()
            }

            # Preserve the original project order.
            selected_projects = [
                project_map[project_id]
                for project_id in original_project_ids
                if project_id in project_map
            ]

        # 5. Prepare information for Gemini.
        job_data = self._job_to_dict(job)
        profile_data = self._profile_to_dict(profile)

        projects_data = [
            self._project_to_dict(project)
            for project in selected_projects
        ]

        # 6. Retrieve the original quality evaluation.
        generation_parameters = (
            original.generation_parameters or {}
        )

        evaluation_data = generation_parameters.get(
            "quality_evaluation"
        )

        # If evaluation feedback was not saved, evaluate
        # the original proposal before improving it.
        if not evaluation_data:
            evaluation_data, _, evaluation_error = (
                await asyncio.to_thread(
                    evaluate_proposal,
                    proposal=original.content,
                    job_data=job_data,
                    profile_data=profile_data,
                    projects_data=projects_data,
                )
            )

            if evaluation_error or not evaluation_data:
                raise RuntimeError(
                    evaluation_error
                    or "Could not evaluate the original proposal."
                )

        # 7. Build the improvement prompt.
        tone = (
            original.tone.value
            if hasattr(original.tone, "value")
            else str(original.tone)
        )

        messages = build_proposal_improvement_prompt(
            proposal=original.content,
            job_data=job_data,
            profile_data=profile_data,
            evaluation_data=evaluation_data,
            projects_data=projects_data,
            tone=tone,
        )

        # 8. Generate improved proposal using Gemini.
        content, model_used, error = await asyncio.to_thread(
            chat_complete,
            messages,
            1200,
            0.5,
        )

        if error or not content:
            raise RuntimeError(
                error or "Proposal improvement failed."
            )

        content = content.strip()

        # 9. Evaluate the improved proposal.
        new_evaluation, evaluation_model, evaluation_error = (
            await asyncio.to_thread(
                evaluate_proposal,
                proposal=content,
                job_data=job_data,
                profile_data=profile_data,
                projects_data=projects_data,
            )
        )

        if evaluation_error or not new_evaluation:
            raise RuntimeError(
                evaluation_error
                or "Improved proposal evaluation failed."
            )

        quality_score = float(
            new_evaluation["quality_score"]
        )

        # 10. Calculate the next version.
        version_result = await self.db.execute(
            select(func.max(Proposal.version)).where(
                Proposal.job_id == original.job_id
            )
        )

        latest_version = version_result.scalar_one_or_none() or 0

        # 11. Save the improved proposal as a new version.
        improved_data = {
            "job_id": original.job_id,
            "profile_id": original.profile_id,
            "version": latest_version + 1,
            "content": content,
            "tone": original.tone,
            "ai_model": model_used or evaluation_model,
            "prompt_version": "v1",
            "quality_score": quality_score,
            "generation_parameters": {
                "attempts": 1,
                "is_acceptable": quality_score >= QUALITY_THRESHOLD,
                "quality_evaluation": new_evaluation,
                "selected_project_count": len(selected_projects),
                "improved_from_proposal_id": str(original.id),
                "previous_quality_score": original.quality_score,
            },
            "projects": selected_projects,
        }

        return await self.repository.create(improved_data)

    # -----------------------------------------------------
    # EXISTING CRUD OPERATIONS
    # -----------------------------------------------------

    async def create_proposal(self, data: dict) -> Proposal:
        return await self.repository.create(data)

    async def get_proposal_by_id(
        self,
        proposal_id: UUID,
    ) -> Proposal | None:
        return await self.repository.get_by_id(proposal_id)

    async def get_proposals_by_job(
        self,
        job_id: UUID,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[Proposal], int]:
        return await self.repository.get_by_job(
            job_id=job_id,
            skip=skip,
            limit=limit,
        )

    async def update_proposal(
        self,
        proposal: Proposal,
        data: dict,
    ) -> Proposal:
        return await self.repository.update(proposal, data)

    async def delete_proposal(
        self,
        proposal: Proposal,
    ) -> None:
        await self.repository.delete(proposal)
