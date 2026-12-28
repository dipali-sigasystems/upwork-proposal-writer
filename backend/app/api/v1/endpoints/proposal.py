
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.enums import ProposalTone
from app.schemas.proposal import (
    ProposalCreate,
    ProposalUpdate,
    ProposalResponse,
    ProposalListResponse,
)
from app.services.proposal_service import ProposalService


router = APIRouter(prefix="/proposals", tags=["Proposals"])


# ---------------------------------------------------------
# Generate an AI proposal
# ---------------------------------------------------------

@router.post(
    "/generate",
    response_model=ProposalResponse,
    status_code=status.HTTP_201_CREATED,
)
async def generate_proposal(
    job_id: UUID,
    profile_id: UUID,
    tone: ProposalTone = ProposalTone.PROFESSIONAL,
    additional_instructions: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    service = ProposalService(db)

    try:
        proposal = await service.generate_and_save_proposal(
            job_id=job_id,
            profile_id=profile_id,
            tone=tone,
            additional_instructions=additional_instructions,
        )

        await db.commit()
        await db.refresh(proposal)

        return proposal

    except ValueError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    except Exception:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate proposal.",
        )


# ---------------------------------------------------------
# Create a proposal manually
# ---------------------------------------------------------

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

    proposal_data = payload.model_dump(exclude_unset=True)

    proposal = await service.create_proposal(proposal_data)

    await db.commit()
    await db.refresh(proposal)

    return proposal


# ---------------------------------------------------------
# Get all proposals for a particular job
# ---------------------------------------------------------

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


# ---------------------------------------------------------
# Get a single proposal
# ---------------------------------------------------------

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


# ---------------------------------------------------------
# Update an existing proposal
# ---------------------------------------------------------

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

    update_data = payload.model_dump(exclude_unset=True)

    proposal = await service.update_proposal(proposal, update_data)

    await db.commit()
    await db.refresh(proposal)

    return proposal


# ---------------------------------------------------------
# Delete an existing proposal
# ---------------------------------------------------------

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



# ---------------------------------------------------------
# Improve an existing AI proposal
# ---------------------------------------------------------

@router.post(
    "/{proposal_id}/improve",
    response_model=ProposalResponse,
    status_code=status.HTTP_201_CREATED,
)
async def improve_proposal(
    proposal_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    service = ProposalService(db)

    try:
        proposal = await service.improve_proposal(
            proposal_id=proposal_id
        )

        await db.commit()
        await db.refresh(proposal)

        return proposal

    except ValueError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    except Exception:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to improve proposal.",
        )

