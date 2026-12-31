
from uuid import UUID
from typing import Any
import math

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.job import Job
from app.models.profile import Profile
from app.models.project import Project
from app.repositories.matching_repository import MatchingRepository

from app.services.embedding_service import calculate_cosine_similarity
from app.services.evaluation import evaluate_freelancer
from app.services.evaluation.requirements import extract_tech_skills


class MatchingError(Exception):
    """Raised when matching fails."""


def _make_json_safe(value: Any) -> Any:
    """Convert evaluation results into JSON-compatible values."""

    if value is None or isinstance(value, (str, bool, int)):
        return value

    if isinstance(value, UUID):
        return str(value)

    if isinstance(value, float):
        return value if math.isfinite(value) else None

    if hasattr(value, "item"):
        return _make_json_safe(value.item())

    if isinstance(value, dict):
        return {
            str(key): _make_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple, set)):
        return [_make_json_safe(item) for item in value]

    if hasattr(value, "value"):
        return _make_json_safe(value.value)

    return str(value)


class MatchingService:
    """Semantic matching followed by detailed freelancer evaluation."""

    def __init__(self, db):
        self.db = db
        self.repository = MatchingRepository(db)

    async def _get_job(self, job_id: UUID) -> Job:
        result = await self.db.execute(
            select(Job).where(Job.id == job_id)
        )

        job = result.scalar_one_or_none()

        if job is None:
            raise MatchingError(f"Job {job_id} not found.")

        if job.embedding is None:
            raise MatchingError(
                "Job embedding not found. Generate it first."
            )

        return job

    async def match_profiles(
        self,
        job_id: UUID,
        top_k: int = 10,
    ) -> list[dict[str, Any]]:

        if top_k <= 0:
            raise MatchingError("top_k must be greater than zero.")

        job = await self._get_job(job_id)

        # Step 1: Fetch active profiles with embeddings.
        result = await self.db.execute(
            select(Profile).where(
                Profile.embedding.is_not(None),
                Profile.is_active.is_(True),
            )
        )

        profiles = result.scalars().all()

        # Step 2: Calculate semantic similarity.
        semantic_matches = []

        for profile in profiles:
            semantic_score = calculate_cosine_similarity(
                list(job.embedding),
                list(profile.embedding),
            )

            semantic_matches.append({
                "profile_id": profile.id,
                "semantic_similarity": max(
                    0.0,
                    min(1.0, float(semantic_score)),
                ),
            })

        # Step 3: Shortlist profiles by semantic similarity.
        semantic_matches.sort(
            key=lambda item: item["semantic_similarity"],
            reverse=True,
        )

        shortlisted = semantic_matches[:top_k]

        if not shortlisted:
            await self.repository.replace_profile_matches(
                job_id,
                [],
            )
            return []

        shortlisted_ids = [
            item["profile_id"]
            for item in shortlisted
        ]

        # Step 4: Load shortlisted profiles and related data.
        result = await self.db.execute(
            select(Profile)
            .where(Profile.id.in_(shortlisted_ids))
            .options(
                selectinload(Profile.skills),
                selectinload(Profile.projects).selectinload(
                    Project.skills
                ),
            )
        )

        loaded_profiles = {
            profile.id: profile
            for profile in result.scalars().unique().all()
        }

        # Step 5: Evaluate shortlisted profiles.
        matches = []

        for semantic_match in shortlisted:
            profile = loaded_profiles.get(
                semantic_match["profile_id"]
            )

            if profile is None:
                continue

            evaluation = evaluate_freelancer(
                profile=profile,
                job=job,
                projects=list(profile.projects),
            )

            suitability_score = evaluation.get(
                "suitability_score"
            )

            if suitability_score is None:
                raise MatchingError(
                    f"Evaluation failed for profile {profile.id}."
                )

            suitability_score = float(suitability_score)

            if not math.isfinite(suitability_score):
                raise MatchingError(
                    f"Invalid suitability score for profile {profile.id}."
                )

            semantic_score = semantic_match[
                "semantic_similarity"
            ]

            matched_requirements = evaluation.get(
                "matched_requirements", []
            )

            missing_requirements = evaluation.get(
                "unmatched_requirements", []
            )

            safe_evaluation = _make_json_safe(evaluation)

            matches.append({
                "profile_id": profile.id,
                "score": round(suitability_score, 2),
                "score_breakdown": {
                    "semantic_similarity": semantic_score,
                    "suitability_score": round(
                        suitability_score, 2
                    ),
                    "component_scores": safe_evaluation.get(
                        "component_scores", {}
                    ),
                    "recommendation": safe_evaluation.get(
                        "recommendation", "REVIEW"
                    ),
                    "evaluation": safe_evaluation,
                },
                "matched_requirements": _make_json_safe(
                    matched_requirements
                ),
                "missing_requirements": _make_json_safe(
                    missing_requirements
                ),
                "explanation": (
                    f"Semantic similarity: "
                    f"{semantic_score * 100:.2f}%. "
                    f"Suitability score: "
                    f"{suitability_score:.2f}%. "
                    f"Recommendation: "
                    f"{evaluation.get('recommendation', 'REVIEW')}."
                ),
            })

        # Step 6: Sort by final suitability score.
        matches.sort(
            key=lambda item: item["score"],
            reverse=True,
        )

        for rank, match in enumerate(matches, start=1):
            match["rank"] = rank

        # Step 7: Save matching results.
        await self.repository.replace_profile_matches(
            job_id,
            matches,
        )

        return matches

    async def match_projects(
        self,
        job_id: UUID,
        top_k: int = 10,
    ) -> list[dict[str, Any]]:

        if top_k <= 0:
            raise MatchingError("top_k must be greater than zero.")

        job = await self._get_job(job_id)

        # Step 1: Fetch projects with embeddings.
        result = await self.db.execute(
            select(Project)
            .options(selectinload(Project.skills))
            .where(Project.embedding.is_not(None))
        )

        projects = result.scalars().unique().all()

        # Step 2: Extract required skills from job description.
        job_description = getattr(job, "description", "") or ""

        required_skills = {
            str(skill).strip().lower()
            for skill in extract_tech_skills(job_description)
            if str(skill).strip()
        }

        matches = []

        # Step 3: Calculate project matching scores.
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

            matched_skills = sorted(
                required_skills.intersection(project_skills)
            )

            missing_skills = sorted(
                required_skills.difference(project_skills)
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
                skill_score = None
                final_score = semantic_similarity

            final_score = round(final_score * 100, 2)

            matches.append({
                "project_id": project.id,
                "score": final_score,
                "score_breakdown": {
                    "semantic_similarity": round(
                        semantic_similarity, 4
                    ),
                    "skill_score": (
                        round(skill_score * 100, 2)
                        if skill_score is not None
                        else None
                    ),
                    "matched_skills": matched_skills,
                    "missing_skills": missing_skills,
                    "required_skills": sorted(required_skills),
                },
                "matched_requirements": matched_skills,
                "missing_requirements": missing_skills,
                "explanation": (
                    f"Project relevance: {final_score:.2f}%. "
                    f"Matched {len(matched_skills)} of "
                    f"{len(required_skills)} required skills."
                ),
            })

        # Step 4: Sort and select top projects.
        matches.sort(
            key=lambda item: item["score"],
            reverse=True,
        )

        matches = matches[:top_k]

        for rank, match in enumerate(matches, start=1):
            match["rank"] = rank

        # Step 5: Save project matching results.
        await self.repository.replace_project_matches(
            job_id,
            matches,
        )

        return matches

    async def match_job(
        self,
        job_id: UUID,
        top_k: int = 10,
    ) -> dict[str, Any]:

        if top_k <= 0:
            raise MatchingError("top_k must be greater than zero.")

        profile_matches = await self.match_profiles(
            job_id,
            top_k,
        )

        project_matches = await self.match_projects(
            job_id,
            top_k,
        )

        return {
            "job_id": str(job_id),
            "profile_matches": profile_matches,
            "project_matches": project_matches,
            "total_profile_matches": len(profile_matches),
            "total_project_matches": len(project_matches),
        }
