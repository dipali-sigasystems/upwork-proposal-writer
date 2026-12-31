
from uuid import UUID
from typing import Any
import logging
import math

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.session import AsyncSession
from app.models.job import Job
from app.models.profile import Profile
from app.models.project import Project
from app.models.matching import MatchResult
from app.models.enums import MatchType

from app.repositories.matching_repository import MatchingRepository

from app.services.embedding_service import calculate_cosine_similarity
from app.services.evaluation import evaluate_freelancer
from app.services.evaluation import extract_tech_skills


logger = logging.getLogger(__name__)


class MatchingError(Exception):
    """Raised when job matching cannot be completed."""


def _make_json_safe(value: Any) -> Any:
    """Convert values into JSON-compatible data."""

    if isinstance(value, UUID):
        return str(value)

    if isinstance(value, float):
        return value if math.isfinite(value) else None

    if isinstance(value, dict):
        return {
            str(key): _make_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple, set)):
        return [
            _make_json_safe(item)
            for item in value
        ]

    if hasattr(value, "item"):
        return _make_json_safe(value.item())

    if hasattr(value, "value"):
        return _make_json_safe(value.value)

    return value


class MatchingService:

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = MatchingRepository(db)

    # --------------------------------------------------
    # GET JOB
    # --------------------------------------------------

    async def _get_job(self, job_id: UUID) -> Job:

        result = await self.db.execute(
            select(Job).where(Job.id == job_id)
        )

        job = result.scalar_one_or_none()

        if not job:
            raise MatchingError("Job not found")

        return job

    # --------------------------------------------------
    # MATCH JOB WITH FREELANCER PROFILES
    # --------------------------------------------------

    async def match_profiles(
        self,
        job_id: UUID,
        top_k: int = 20,
    ) -> list[dict]:

        job = await self._get_job(job_id)

        if not job.embedding:
            raise MatchingError(
                "Job embedding not found. Generate job embedding first."
            )

        result = await self.db.execute(
            select(Profile)
            .options(
                selectinload(Profile.skills),
                selectinload(Profile.projects).selectinload(
                    Project.skills
                ),
            )
            .where(Profile.is_active.is_(True))
        )

        profiles = list(
            result.scalars().unique().all()
        )

        profile_candidates = []

        for profile in profiles:

            if not profile.embedding:
                continue

            semantic_similarity = calculate_cosine_similarity(
                job.embedding,
                profile.embedding,
            )

            profile_candidates.append({
                "profile": profile,
                "semantic_similarity": semantic_similarity,
            })

        profile_candidates.sort(
            key=lambda item: item["semantic_similarity"],
            reverse=True,
        )

        profile_candidates = profile_candidates[:top_k]

        profile_matches = []

        for candidate in profile_candidates:

            profile = candidate["profile"]

            semantic_similarity = candidate[
                "semantic_similarity"
            ]

            evaluation = evaluate_freelancer(
                job=job,
                profile=profile,
                projects=list(profile.projects),
            )

            suitability_score = evaluation.get(
                "suitability_score",
                0,
            )

            final_score = (
                semantic_similarity * 0.60
                + (suitability_score / 100) * 0.40
            ) * 100

            profile_matches.append({
                "profile_id": profile.id,

                "score": round(final_score, 2),

                "score_breakdown": {
                    "semantic_similarity": round(
                        semantic_similarity, 4
                    ),

                    "suitability_score": suitability_score,

                    "component_scores": evaluation.get(
                        "component_scores", {}
                    ),

                    "recommendation": evaluation.get(
                        "recommendation"
                    ),

                    "evaluation": _make_json_safe(
                        evaluation
                    ),
                },

                "matched_requirements": evaluation.get(
                    "matched_requirements",
                    [],
                ),

                "missing_requirements": evaluation.get(
                    "missing_requirements",
                    [],
                ),

                "explanation": evaluation.get(
                    "explanation",
                    "",
                ),
            })

        profile_matches.sort(
            key=lambda item: item["score"],
            reverse=True,
        )

        for rank, item in enumerate(
            profile_matches,
            start=1,
        ):
            item["rank"] = rank

        await self.repository.replace_profile_matches(
            job_id=job_id,
            matches=profile_matches,
        )

        return profile_matches

    # --------------------------------------------------
    # MATCH JOB WITH ALL PROJECTS (GLOBAL MATCHING)
    # --------------------------------------------------

    async def match_projects(
        self,
        job_id: UUID,
        top_k: int = 20,
    ) -> list[dict]:

        job = await self._get_job(job_id)

        if not job.embedding:
            raise MatchingError(
                "Job embedding not found. Generate job embedding first."
            )

        result = await self.db.execute(
            select(Project)
            .options(
                selectinload(Project.skills)
            )
            .where(Project.embedding.is_not(None))
        )

        projects = list(
            result.scalars().unique().all()
        )

        job_skills = set(
            extract_tech_skills(
                f"{job.title} {job.description}"
            )
        )

        project_matches = []

        for project in projects:

            if not project.embedding:
                continue

            semantic_similarity = calculate_cosine_similarity(
                job.embedding,
                project.embedding,
            )

            project_skills = {
                skill.name.lower()
                for skill in project.skills
            }

            matched_skills = job_skills.intersection(
                project_skills
            )

            missing_skills = job_skills.difference(
                project_skills
            )

            skill_score = (
                len(matched_skills) / len(job_skills)
                if job_skills
                else 0
            )

            final_score = (
                semantic_similarity * 0.60
                + skill_score * 0.40
            ) * 100

            project_matches.append({
                "project_id": project.id,

                "score": round(final_score, 2),

                "score_breakdown": {
                    "semantic_similarity": round(
                        semantic_similarity, 4
                    ),
                    "skill_score": round(
                        skill_score, 4
                    ),
                },

                "matched_requirements": list(
                    matched_skills
                ),

                "missing_requirements": list(
                    missing_skills
                ),

                "explanation": (
                    "Project matched based on semantic similarity "
                    "and technical skills."
                ),
            })

        project_matches.sort(
            key=lambda item: item["score"],
            reverse=True,
        )

        project_matches = project_matches[:top_k]

        for rank, item in enumerate(
            project_matches,
            start=1,
        ):
            item["rank"] = rank

        await self.repository.replace_project_matches(
            job_id=job_id,
            matches=project_matches,
        )

        return project_matches

    # --------------------------------------------------
    # GET PROFILE MATCHES BY JOB
    # --------------------------------------------------

    async def get_matches_by_job(
        self,
        job_id: UUID,
        skip: int = 0,
        limit: int = 20,
    ):

        matches = await self.repository.get_job_matches(
            job_id=job_id,
            match_type=MatchType.PROFILE,
        )

        total = len(matches)

        return (
            matches[skip:skip + limit],
            total,
        )

    # --------------------------------------------------
    # GET MATCH BY ID
    # --------------------------------------------------

    async def get_match_by_id(
    self,
    match_id: UUID,
) -> MatchResult | None:
        result = await self.db.execute(
        select(MatchResult)
        .options(
            selectinload(
                MatchResult.profile_project_matches
            )
        )
        .where(MatchResult.id == match_id)
    )
        return result.scalar_one_or_none()

    # --------------------------------------------------
    # CREATE MATCH
    # --------------------------------------------------

    async def create_match(
        self,
        match_data: dict,
    ) -> MatchResult:

        match = MatchResult(**match_data)

        self.db.add(match)

        await self.db.flush()
        await self.db.refresh(match)

        return match

    # --------------------------------------------------
    # UPDATE MATCH
    # --------------------------------------------------

    async def update_match(
        self,
        match: MatchResult,
        update_data: dict,
    ) -> MatchResult:

        for key, value in update_data.items():

            if hasattr(match, key):
                setattr(match, key, value)

        await self.db.flush()

        return match

    # --------------------------------------------------
    # DELETE MATCH
    # --------------------------------------------------

    async def delete_match(
        self,
        match: MatchResult,
    ) -> None:

        await self.db.delete(match)

        await self.db.flush()

    # --------------------------------------------------
    # RUN PROFILE MATCHING (API)
    # --------------------------------------------------

    async def match_job(
        self,
        job_id: UUID,
        profile_top_k: int = 20,
    ) -> dict:

        profile_matches = await self.match_profiles(
            job_id=job_id,
            top_k=profile_top_k,
        )

        return {
            "job_id": str(job_id),
            "total_profiles": len(profile_matches),
            "profile_matches": _make_json_safe(
                profile_matches
            ),
        }
