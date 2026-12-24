
from uuid import UUID
from typing import Any
import math

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.job import Job
from app.models.profile import Profile
from app.models.project import Project
from app.models.proposal import Proposal
from app.models.enums import ProposalTone

from app.repositories.proposal_repository import ProposalRepository

from app.services.proposal_generation.generator import generate_proposal
from app.services.embedding_service import calculate_cosine_similarity
from app.services.evaluation.requirements import extract_tech_skills


class ProposalService:
    """Handles proposal CRUD, generation, and regeneration."""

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
        """
        Rank the freelancer's projects against the job.

        Scoring:
        - 60% semantic similarity
        - 40% skill matching

        Returns the top matching projects.
        """

        if not projects:
            return []

        if job.embedding is None:
            raise ValueError(
                "Job embedding not found. Generate the job embedding first."
            )

        required_skills = {
            str(skill).strip().lower()
            for skill in extract_tech_skills(
                job.description or ""
            )
            if str(skill).strip()
        }

        ranked_projects = []

        for project in projects:

            if project.embedding is None:
                continue

            # Calculate semantic similarity.
            semantic_similarity = calculate_cosine_similarity(
                list(job.embedding),
                list(project.embedding),
            )

            semantic_similarity = max(
                0.0,
                min(1.0, float(semantic_similarity)),
            )

            # Get project skills.
            project_skills = {
                str(skill.name).strip().lower()
                for skill in (project.skills or [])
                if getattr(skill, "name", None)
            }

            # Calculate skill matching.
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

            ranked_projects.append(
                (project, final_score)
            )

        # Highest relevance first.
        ranked_projects.sort(
            key=lambda item: item[1],
            reverse=True,
        )

        # Select up to three projects.
        selected_projects = [
            project
            for project, score in ranked_projects[:top_k]
        ]

        return selected_projects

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

        # 1. Fetch job.
        job_result = await self.db.execute(
            select(Job).where(Job.id == job_id)
        )

        job = job_result.scalar_one_or_none()

        if not job:
            raise ValueError("Job not found.")

        # 2. Fetch profile and its projects.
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

        # 3. Prepare job and profile data.
        job_data = self._job_to_dict(job)
        profile_data = self._profile_to_dict(profile)

        # 4. Select the top matching projects.
        selected_projects = self._select_top_projects(
            job=job,
            projects=list(profile.projects),
            top_k=self.MAX_PROJECTS,
        )

        # 5. Convert selected projects into prompt data.
        projects_data = [
            self._project_to_dict(project)
            for project in selected_projects
        ]

        # 6. Generate and automatically evaluate proposal.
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
                result.get("error")
                or "Proposal generation failed."
            )

        # 7. Determine next proposal version.
        version_result = await self.db.execute(
            select(func.max(Proposal.version)).where(
                Proposal.job_id == job_id
            )
        )

        latest_version = version_result.scalar_one_or_none() or 0
        next_version = latest_version + 1

        # 8. Save proposal with selected projects only.
        proposal_data = {
            "job_id": job_id,
            "profile_id": profile_id,
            "version": next_version,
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

        proposal = await self.repository.create(proposal_data)

        return proposal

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
