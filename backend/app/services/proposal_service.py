
import asyncio
import logging
import math
from uuid import UUID
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

# Models
from app.models.job import Job
from app.models.profile import Profile
from app.models.project import Project
from app.models.proposal import Proposal
from app.models.enums import ProposalTone

# Schemas
from app.schemas.proposal import (
    JobProposalData,
    ProfileProposalData,
    ProjectProposalData,
)

# Repository
from app.repositories.proposal_repository import ProposalRepository

# Services
from app.services.matching_service import (
    MatchingService,
    MatchingError,
)
from app.services.embedding_service import calculate_cosine_similarity
from app.services.evaluation.requirements import extract_tech_skills
from app.services.llm_client import chat_complete

# Proposal generation
from app.services.proposal_generation.generator import generate_proposal
from app.services.proposal_generation.prompts import (
    build_proposal_improvement_prompt,
)
from app.services.proposal_generation.quality_evaluator import (
    evaluate_proposal,
    QUALITY_THRESHOLD,
)


logger = logging.getLogger(__name__)


class ProposalService:
    """Handles proposal CRUD, generation, and improvement."""

    MAX_PROJECTS = 3
    PROFILE_MATCH_LIMIT = 10

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = ProposalRepository(db)

    # -----------------------------------------------------
    # DATA PREPARATION
    # -----------------------------------------------------

    @staticmethod
    def _prepare_proposal_data(
        job: Job,
        profile: Profile,
        selected_projects: list[Project],
    ) -> tuple[dict, dict, list[dict]]:

        job_data = JobProposalData.model_validate(
            job
        ).model_dump(mode="json")

        profile_data = ProfileProposalData.model_validate(
            profile
        ).model_dump(mode="json")

        projects_data = [
            ProjectProposalData.model_validate(
                project
            ).model_dump(mode="json")
            for project in selected_projects
        ]

        return job_data, profile_data, projects_data

    # -----------------------------------------------------
    # PROJECT MATCHING
    # -----------------------------------------------------

    @staticmethod
    def _rank_top_projects(
        job: Job,
        projects: list[Project],
        top_k: int = 3,
    ) -> list[tuple[Project, float]]:

        if not projects:
            return []

        if job.embedding is None:
            raise ValueError(
                "Job embedding not found. "
                "Generate the job embedding first."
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

            # Skip projects without embeddings
            if project.embedding is None:
                logger.warning(
                    "Skipping project %s because embedding is missing.",
                    project.id,
                )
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

            final_score = round(
                final_score * 100,
                2,
            )

            if not math.isfinite(final_score):
                continue

            ranked_projects.append(
                (project, final_score)
            )

        ranked_projects.sort(
            key=lambda item: item[1],
            reverse=True,
        )

        return ranked_projects[:top_k]

    @staticmethod
    def _select_top_projects(
        job: Job,
        projects: list[Project],
        top_k: int = 3,
    ) -> list[Project]:

        ranked_projects = ProposalService._rank_top_projects(
            job=job,
            projects=projects,
            top_k=top_k,
        )

        return [
            project
            for project, score in ranked_projects
        ]

    # -----------------------------------------------------
    # PROPOSAL GENERATION
    # -----------------------------------------------------

    async def generate_and_save_proposal(
        self,
        job_id: UUID,
        tone: ProposalTone = ProposalTone.PROFESSIONAL,
        evaluation_data: dict | None = None,
        additional_instructions: str | None = None,
    ) -> dict[str, Any]:

        # 1. Get job
        job_result = await self.db.execute(
            select(Job).where(
                Job.id == job_id
            )
        )

        job = job_result.scalar_one_or_none()

        if not job:
            raise ValueError("Job not found.")

        # 2. Match job against active profiles
        matching_service = MatchingService(self.db)

        try:
            profile_matches = await matching_service.match_profiles(
                job_id=job_id,
                top_k=self.PROFILE_MATCH_LIMIT,
            )

        except MatchingError as exc:
            raise ValueError(str(exc)) from exc

        if not profile_matches:
            raise ValueError(
                "No suitable active freelancer profile found."
            )

        # 3. Select highest-scoring profile
        best_match = profile_matches[0]
        best_profile_id = best_match["profile_id"]

        logger.info(
            "Selected best profile: %s with score: %s",
            best_profile_id,
            best_match["score"],
        )

        # 4. Fetch best profile with projects and skills
        profile_result = await self.db.execute(
            select(Profile)
            .options(
                selectinload(Profile.skills),
                selectinload(
                    Profile.projects
                ).selectinload(Project.skills),
            )
            .where(
                Profile.id == best_profile_id,
                Profile.is_active.is_(True),
            )
        )

        profile = profile_result.scalar_one_or_none()

        if not profile:
            raise ValueError(
                "Selected freelancer profile not found."
            )

        # 5. Debug and check selected profile projects
        profile_projects = list(profile.projects)

        logger.info(
            "Selected profile %s has %s associated projects.",
            profile.id,
            len(profile_projects),
        )

        for project in profile_projects:
            logger.info(
                "Project ID: %s | Name: %s | Embedding exists: %s",
                project.id,
                project.name,
                project.embedding is not None,
            )

        # 6. Rank projects belonging ONLY to selected profile
        ranked_projects = self._rank_top_projects(
            job=job,
            projects=profile_projects,
            top_k=self.MAX_PROJECTS,
        )

        selected_projects = [
            project
            for project, score in ranked_projects
        ]

        logger.info(
            "Selected %s matching projects for profile %s.",
            len(selected_projects),
            profile.id,
        )

        # 7. Prepare proposal data
        job_data, profile_data, projects_data = (
            self._prepare_proposal_data(
                job,
                profile,
                selected_projects,
            )
        )

        # 8. Convert tone to string
        tone_value = (
            tone.value
            if isinstance(tone, ProposalTone)
            else str(tone)
        )

        # 9. Generate proposal using Gemini
        result = await generate_proposal(
            job_data=job_data,
            profile_data=profile_data,
            projects_data=projects_data,
            evaluation_data=evaluation_data,
            tone=tone_value,
            additional_instructions=additional_instructions,
        )

        if not result or not result.get("content"):
            raise ValueError(
                result.get("error", "Proposal generation failed.")
                if result
                else "Proposal generation failed."
            )

        # 10. Calculate next proposal version
        version_result = await self.db.execute(
            select(
                func.max(Proposal.version)
            ).where(
                Proposal.job_id == job_id
            )
        )

        current_version = (
            version_result.scalar_one_or_none() or 0
        )

        # 11. Prepare proposal data
        proposal_data = {
            "job_id": job_id,
            "profile_id": profile.id,
            "version": current_version + 1,
            "content": result["content"],
            "tone": tone,
            "ai_model": result.get(
                "model_used",
                "gemini-2.5-flash",
            ),
            "prompt_version": result.get(
                "prompt_version",
                "v1",
            ),
            "quality_score": result.get(
                "quality_score"
            ),
            "generation_parameters": {
                "attempts": result.get(
                    "attempts",
                    1,
                ),
                "is_acceptable": result.get(
                    "is_acceptable",
                    False,
                ),
                "quality_evaluation": result.get(
                    "quality_evaluation"
                ),
                "selected_project_count": len(
                    selected_projects
                ),
                "selected_profile_match_score": best_match[
                    "score"
                ],
                "error": result.get("error"),
            },
            "projects": selected_projects,
        }

        # 12. Save proposal
        saved_proposal = await self.repository.create(
            proposal_data
        )

        # 13. Return proposal and matching information
        return {
            "proposal": saved_proposal,

            "profile_matching": {
                "top_match_profile": best_match,
                "all_matched_profiles": profile_matches,
            },

            "project_matching": {
                "top_match_projects": [
                    {
                        "project_id": project.id,
                        "project_name": project.name,
                        "match_score": score,
                    }
                    for project, score in ranked_projects
                ],
                "selected_project_count": len(
                    selected_projects
                ),
            },
        }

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

        # 1. Fetch original proposal
        original = await self.repository.get_by_id(
            proposal_id
        )

        if not original:
            raise ValueError("Proposal not found.")

        # 2. Fetch associated job
        job_result = await self.db.execute(
            select(Job).where(
                Job.id == original.job_id
            )
        )

        job = job_result.scalar_one_or_none()

        if not job:
            raise ValueError(
                "Associated job not found."
            )

        # 3. Fetch associated freelancer profile
        profile_result = await self.db.execute(
            select(Profile)
            .options(
                selectinload(Profile.skills)
            )
            .where(
                Profile.id == original.profile_id
            )
        )

        profile = profile_result.scalar_one_or_none()

        if not profile:
            raise ValueError(
                "Associated freelancer profile not found."
            )

        # 4. Fetch original proposal projects
        original_project_ids = [
            project.id
            for project in (original.projects or [])
        ]

        selected_projects = []

        if original_project_ids:

            projects_result = await self.db.execute(
                select(Project)
                .where(
                    Project.id.in_(original_project_ids)
                )
                .options(
                    selectinload(Project.skills)
                )
            )

            project_map = {
                project.id: project
                for project in projects_result.scalars().all()
            }

            selected_projects = [
                project_map[project_id]
                for project_id in original_project_ids
                if project_id in project_map
            ]

        # 5. Prepare data using Pydantic
        job_data, profile_data, projects_data = (
            self._prepare_proposal_data(
                job,
                profile,
                selected_projects,
            )
        )

        # 6. Retrieve original quality evaluation
        generation_parameters = (
            original.generation_parameters or {}
        )

        evaluation_data = generation_parameters.get(
            "quality_evaluation"
        )

        if not evaluation_data:

            (
                evaluation_data,
                _,
                evaluation_error,
            ) = await asyncio.to_thread(
                evaluate_proposal,
                proposal=original.content,
                job_data=job_data,
                profile_data=profile_data,
                projects_data=projects_data,
            )

            if evaluation_error or not evaluation_data:
                raise RuntimeError(
                    evaluation_error
                    or "Could not evaluate the original proposal."
                )

        # 7. Build improvement prompt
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

        # 8. Generate improved proposal using Gemini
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

        # 9. Evaluate improved proposal
        (
            new_evaluation,
            evaluation_model,
            evaluation_error,
        ) = await asyncio.to_thread(
            evaluate_proposal,
            proposal=content,
            job_data=job_data,
            profile_data=profile_data,
            projects_data=projects_data,
        )

        if evaluation_error or not new_evaluation:
            raise RuntimeError(
                evaluation_error
                or "Improved proposal evaluation failed."
            )

        quality_score = float(
            new_evaluation["quality_score"]
        )

        # 10. Calculate next version
        version_result = await self.db.execute(
            select(
                func.max(Proposal.version)
            ).where(
                Proposal.job_id == original.job_id
            )
        )

        latest_version = (
            version_result.scalar_one_or_none() or 0
        )

        # 11. Prepare improved proposal data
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
                "is_acceptable": (
                    quality_score >= QUALITY_THRESHOLD
                ),
                "quality_evaluation": new_evaluation,
                "selected_project_count": len(
                    selected_projects
                ),
                "improved_from_proposal_id": str(
                    original.id
                ),
                "previous_quality_score": (
                    original.quality_score
                ),
            },
            "projects": selected_projects,
        }

        # 12. Save as a new proposal version
        return await self.repository.create(
            improved_data
        )

    # -----------------------------------------------------
    # EXISTING CRUD OPERATIONS
    # -----------------------------------------------------

    async def create_proposal(
        self,
        data: dict,
    ) -> Proposal:
        return await self.repository.create(data)

    async def get_proposal_by_id(
        self,
        proposal_id: UUID,
    ) -> Proposal | None:
        return await self.repository.get_by_id(
            proposal_id
        )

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
        return await self.repository.update(
            proposal,
            data,
        )

    async def delete_proposal(
        self,
        proposal: Proposal,
    ) -> None:
        await self.repository.delete(proposal)
