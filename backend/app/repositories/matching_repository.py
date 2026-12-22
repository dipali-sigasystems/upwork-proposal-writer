
from uuid import UUID
from typing import Any

from sqlalchemy import delete, select

from app.models.matching import MatchResult
from app.models.enums import MatchType


class MatchingRepository:
    """Repository for managing AI matching results."""

    def __init__(self, db):
        self.db = db

    async def replace_profile_matches(
        self,
        job_id: UUID,
        matches: list[dict[str, Any]],
    ) -> list[MatchResult]:
        """Replace existing profile matches for a job."""

        await self.db.execute(
            delete(MatchResult).where(
                MatchResult.job_id == job_id,
                MatchResult.match_type == MatchType.PROFILE,
            )
        )

        results = []

        for item in matches:
            result = MatchResult(
                job_id=job_id,
                match_type=MatchType.PROFILE,
                profile_id=item["profile_id"],
                project_id=None,
                score=item["score"],
                rank=item["rank"],
                score_breakdown=item.get("score_breakdown", {}),
                explanation=item.get("explanation"),
                matched_requirements=item.get(
                    "matched_requirements", []
                ),
                missing_requirements=item.get(
                    "missing_requirements", []
                ),
            )

            results.append(result)

        self.db.add_all(results)
        await self.db.flush()

        return results

    async def replace_project_matches(
        self,
        job_id: UUID,
        matches: list[dict[str, Any]],
    ) -> list[MatchResult]:
        """Replace existing project matches for a job."""

        await self.db.execute(
            delete(MatchResult).where(
                MatchResult.job_id == job_id,
                MatchResult.match_type == MatchType.PROJECT,
            )
        )

        results = []

        for item in matches:
            result = MatchResult(
                job_id=job_id,
                match_type=MatchType.PROJECT,
                profile_id=None,
                project_id=item["project_id"],
                score=item["score"],
                rank=item["rank"],
                score_breakdown=item.get("score_breakdown", {}),
                explanation=item.get("explanation"),
                matched_requirements=item.get(
                    "matched_requirements", []
                ),
                missing_requirements=item.get(
                    "missing_requirements", []
                ),
            )

            results.append(result)

        self.db.add_all(results)
        await self.db.flush()

        return results

    async def get_job_matches(
        self,
        job_id: UUID,
        match_type: MatchType | None = None,
    ) -> list[MatchResult]:
        """Retrieve matching results for a job."""

        query = select(MatchResult).where(
            MatchResult.job_id == job_id
        )

        if match_type is not None:
            query = query.where(
                MatchResult.match_type == match_type
            )

        query = query.order_by(MatchResult.rank.asc())

        result = await self.db.execute(query)

        return list(result.scalars().all())

    async def delete_job_matches(
        self,
        job_id: UUID,
    ) -> None:
        """Delete all matching results for a job."""

        await self.db.execute(
            delete(MatchResult).where(
                MatchResult.job_id == job_id
            )
        )

        await self.db.flush()
