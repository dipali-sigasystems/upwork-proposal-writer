
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.proposal import (
    ProposalCreate,
    ProposalUpdate,
    ProposalResponse,
    ProposalListResponse,
)
from app.services.proposal_service import ProposalService


router = APIRouter(prefix="/proposals", tags=["Proposals"])


# Create a new proposal.
@router.post(
    "/",
    response_model=ProposalResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_proposal(
    payload: ProposalCreate,
    db: AsyncSession = Depends(get_db),
):
    service = ProposalService(db)

    # Convert the Pydantic schema into a dictionary.
    proposal_data = payload.model_dump(exclude_unset=True)

    # Create the proposal through the service.
    proposal = await service.create_proposal(proposal_data)

    # Save the transaction.
    await db.commit()

    # Reload database-generated values.
    await db.refresh(proposal)

    return proposal


# Get all proposals for a particular job.
@router.get("/", response_model=ProposalListResponse)
async def get_proposals_by_job(
    job_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    service = ProposalService(db)

    proposals, total = await service.get_proposals_by_job(
        job_id=job_id,
        skip=skip,
        limit=limit,
    )

    return {"items": proposals, "total": total}


# Get a single proposal by its UUID.
@router.get("/{proposal_id}", response_model=ProposalResponse)
async def get_proposal_by_id(
    proposal_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    service = ProposalService(db)

    proposal = await service.get_proposal_by_id(proposal_id)

    if not proposal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proposal not found",
        )

    return proposal


# Update an existing proposal.
@router.patch("/{proposal_id}", response_model=ProposalResponse)
async def update_proposal(
    proposal_id: UUID,
    payload: ProposalUpdate,
    db: AsyncSession = Depends(get_db),
):
    service = ProposalService(db)

    proposal = await service.get_proposal_by_id(proposal_id)

    if not proposal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proposal not found",
        )

    # Include only fields supplied in the request.
    update_data = payload.model_dump(exclude_unset=True)

    proposal = await service.update_proposal(proposal, update_data)

    await db.commit()
    await db.refresh(proposal)

    return proposal


# Delete an existing proposal.
@router.delete(
    "/{proposal_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_proposal(
    proposal_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    service = ProposalService(db)

    proposal = await service.get_proposal_by_id(proposal_id)

    if not proposal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proposal not found",
        )

    await service.delete_proposal(proposal)

    await db.commit()

    return None
