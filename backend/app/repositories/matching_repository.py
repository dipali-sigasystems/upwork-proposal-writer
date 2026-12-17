from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.matching import MatchResult


class MatchingRepository:
    """Handles database operations for matching results."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, data: dict) -> MatchResult:
        match = MatchResult(**data)
        self.db.add(match)
        await self.db.flush()
        await self.db.refresh(match)
        return match

    async def get_by_id(self, match_id: UUID) -> MatchResult | None:
        result = await self.db.execute(
            select(MatchResult).where(MatchResult.id == match_id)
        )
        return result.scalar_one_or_none()

    async def get_by_job(
        self,
        job_id: UUID,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[MatchResult], int]:
        result = await self.db.execute(
            select(MatchResult)
            .where(MatchResult.job_id == job_id)
            .order_by(MatchResult.rank.asc())
            .offset(skip)
            .limit(limit)
        )

        matches = list(result.scalars().all())

        count_result = await self.db.execute(
            select(func.count())
            .select_from(MatchResult)
            .where(MatchResult.job_id == job_id)
        )

        total = count_result.scalar_one()

        return matches, total

    async def update(
        self,
        match: MatchResult,
        data: dict,
    ) -> MatchResult:
        for key, value in data.items():
            setattr(match, key, value)

        await self.db.flush()
        await self.db.refresh(match)

        return match

    async def delete(self, match: MatchResult) -> None:
        await self.db.delete(match)
        await self.db.flush()