from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.matching import (
    MatchingCreate,
    MatchingUpdate,
    MatchingResponse,
    MatchingListResponse,
)
from app.services.matching_service import MatchingService


router = APIRouter(prefix="/matches", tags=["Matching"])


@router.post(
    "/",
    response_model=MatchingResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_match(
    payload: MatchingCreate,
    db: AsyncSession = Depends(get_db),
):
    service = MatchingService(db)

    match_data = payload.model_dump(mode="json", exclude_unset=True)

    match = await service.create_match(match_data)

    await db.commit()
    await db.refresh(match)

    return match


@router.get("/", response_model=MatchingListResponse)
async def get_matches_by_job(
    job_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    service = MatchingService(db)

    matches, total = await service.get_matches_by_job(
        job_id=job_id,
        skip=skip,
        limit=limit,
    )

    return {
        "items": matches,
        "total": total,
    }


@router.get("/{match_id}", response_model=MatchingResponse)
async def get_match_by_id(
    match_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    service = MatchingService(db)

    match = await service.get_match_by_id(match_id)

    if not match:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Matching result not found",
        )

    return match


@router.patch("/{match_id}", response_model=MatchingResponse)
async def update_match(
    match_id: UUID,
    payload: MatchingUpdate,
    db: AsyncSession = Depends(get_db),
):
    service = MatchingService(db)

    match = await service.get_match_by_id(match_id)

    if not match:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Matching result not found",
        )

    update_data = payload.model_dump(
        mode="json",
        exclude_unset=True,
    )

    match = await service.update_match(match, update_data)

    await db.commit()
    await db.refresh(match)

    return match


@router.delete(
    "/{match_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_match(
    match_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    service = MatchingService(db)

    match = await service.get_match_by_id(match_id)

    if not match:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Matching result not found",
        )

    await service.delete_match(match)

    await db.commit()

    return None