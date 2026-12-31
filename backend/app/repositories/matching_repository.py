
from uuid import UUID
from typing import Any
import math

from sqlalchemy import delete, select
from sqlalchemy.orm import selectinload

from app.models.matching import MatchResult
from app.models.enums import MatchType


def _make_json_safe(value: Any) -> Any:
    """Convert values into JSON-compatible values."""

    if value is None or isinstance(value, (str, bool, int)):
        return value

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

    return str(value)


class MatchingRepository:
    """Repository for managing AI matching results."""

    def __init__(self, db):
        self.db = db

    # --------------------------------------------------
    # REPLACE PROFILE MATCHES
    # --------------------------------------------------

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
                score_breakdown=_make_json_safe(
                    item.get("score_breakdown", {})
                ),
                explanation=item.get("explanation"),
                matched_requirements=_make_json_safe(
                    item.get("matched_requirements", [])
                ),
                missing_requirements=_make_json_safe(
                    item.get("missing_requirements", [])
                ),
            )

            results.append(result)

        self.db.add_all(results)

        await self.db.flush()

        return results

    # --------------------------------------------------
    # REPLACE GLOBAL PROJECT MATCHES
    # --------------------------------------------------

    async def replace_project_matches(
        self,
        job_id: UUID,
        matches: list[dict[str, Any]],
    ) -> list[MatchResult]:
        """Replace existing global project matches for a job."""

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
                score_breakdown=_make_json_safe(
                    item.get("score_breakdown", {})
                ),
                explanation=item.get("explanation"),
                matched_requirements=_make_json_safe(
                    item.get("matched_requirements", [])
                ),
                missing_requirements=_make_json_safe(
                    item.get("missing_requirements", [])
                ),
            )

            results.append(result)

        self.db.add_all(results)

        await self.db.flush()

        return results

    # --------------------------------------------------
    # GET MATCHES BY JOB
    # --------------------------------------------------

    async def get_job_matches(
        self,
        job_id: UUID,
        match_type: MatchType | None = None,
    ) -> list[MatchResult]:
        """Retrieve matching results for a job."""

        query = (
            select(MatchResult)
            .options(
                selectinload(
                    MatchResult.profile_project_matches
                )
            )
            .where(MatchResult.job_id == job_id)
        )

        if match_type is not None:
            query = query.where(
                MatchResult.match_type == match_type
            )

        query = query.order_by(
            MatchResult.rank.asc()
        )

        result = await self.db.execute(query)

        return list(result.scalars().unique().all())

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
    # DELETE ALL MATCHES FOR JOB
    # --------------------------------------------------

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
