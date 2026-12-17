from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.matching import MatchResult
from app.repositories.matching_repository import MatchingRepository


class MatchingService:
    """Handles business logic for matching results."""

    def __init__(self, db: AsyncSession):
        self.repository = MatchingRepository(db)

    async def create_match(self, data: dict) -> MatchResult:
        return await self.repository.create(data)

    async def get_match_by_id(self, match_id: UUID) -> MatchResult | None:
        return await self.repository.get_by_id(match_id)

    async def get_matches_by_job(
        self,
        job_id: UUID,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[MatchResult], int]:
        return await self.repository.get_by_job(
            job_id=job_id,
            skip=skip,
            limit=limit,
        )

    async def update_match(
        self,
        match: MatchResult,
        data: dict,
    ) -> MatchResult:
        return await self.repository.update(match, data)

    async def delete_match(self, match: MatchResult) -> None:
        await self.repository.delete(match)