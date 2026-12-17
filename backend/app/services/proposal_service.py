
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.proposal import Proposal
from app.repositories.proposal_repository import ProposalRepository


class ProposalService:
    """Handles business logic for proposals."""

    def __init__(self, db: AsyncSession):
        # Create repository object to access database operations.
        self.repository = ProposalRepository(db)

    # Create a new proposal.
    async def create_proposal(self, data: dict) -> Proposal:
        return await self.repository.create(data)

    # Get a proposal using its UUID.
    async def get_proposal_by_id(
        self,
        proposal_id: UUID,
    ) -> Proposal | None:
        return await self.repository.get_by_id(proposal_id)

    # Get all proposals belonging to a particular job.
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

    # Update an existing proposal.
    async def update_proposal(
        self,
        proposal: Proposal,
        data: dict,
    ) -> Proposal:
        return await self.repository.update(proposal, data)

    # Delete an existing proposal.
    async def delete_proposal(self, proposal: Proposal) -> None:
        await self.repository.delete(proposal)
