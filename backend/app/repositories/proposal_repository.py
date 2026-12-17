
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.proposal import Proposal


class ProposalRepository:
    """Handles database operations for proposals."""

    def __init__(self, db: AsyncSession):
        # Store the database session.
        self.db = db

    # Create a new proposal.
    async def create(self, data: dict) -> Proposal:
        proposal = Proposal(**data)

        # Add proposal to the database session.
        self.db.add(proposal)

        # Execute pending SQL statements without committing.
        await self.db.flush()

        # Load generated database values.
        await self.db.refresh(proposal)

        return proposal

    # Get a proposal using its UUID.
    async def get_by_id(self, proposal_id: UUID) -> Proposal | None:
        result = await self.db.execute(
            select(Proposal)
            .options(selectinload(Proposal.projects))
            .where(Proposal.id == proposal_id)
        )

        return result.scalar_one_or_none()

    # Get all proposals for a particular job.
    async def get_by_job(
        self,
        job_id: UUID,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[Proposal], int]:

        # Fetch proposals with pagination.
        result = await self.db.execute(
            select(Proposal)
            .options(selectinload(Proposal.projects))
            .where(Proposal.job_id == job_id)
            .order_by(Proposal.created_at.desc())
            .offset(skip)
            .limit(limit)
        )

        proposals = list(result.scalars().all())

        # Count total proposals for this job.
        count_result = await self.db.execute(
            select(func.count())
            .select_from(Proposal)
            .where(Proposal.job_id == job_id)
        )

        total = count_result.scalar_one()

        return proposals, total

    # Update an existing proposal.
    async def update(self, proposal: Proposal, data: dict) -> Proposal:

        for key, value in data.items():
            setattr(proposal, key, value)

        # Apply changes to the database transaction.
        await self.db.flush()

        # Reload updated values.
        await self.db.refresh(proposal)

        return proposal

    # Delete an existing proposal.
    async def delete(self, proposal: Proposal) -> None:

        await self.db.delete(proposal)

        # Execute the DELETE statement.
        await self.db.flush()
