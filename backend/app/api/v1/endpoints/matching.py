
from uuid import UUID
import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db

from app.schemas.matching import (
    MatchingCreate,
    MatchingUpdate,
    MatchingResponse,
    MatchingListResponse,
)

from app.services.matching_service import (
    MatchingService,
    MatchingError,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/matches",
    tags=["Matching"],
)


# --------------------------------------------------
# CREATE MATCH
# --------------------------------------------------

# @router.post(
#     "/",
#     response_model=MatchingResponse,
#     status_code=status.HTTP_201_CREATED,
# )
# async def create_match(
#     payload: MatchingCreate,
#     db: AsyncSession = Depends(get_db),
# ):
#     service = MatchingService(db)

#     try:
#         match_data = payload.model_dump(
#             mode="json",
#             exclude_unset=True,
#         )

#         match = await service.create_match(match_data)

#         await db.commit()

#         match = await service.get_match_by_id(match.id)

#         return match

#     except Exception:
#         await db.rollback()
#         logger.exception("Failed to create match")

#         raise HTTPException(
#             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             detail="Failed to create matching result.",
#         )


# --------------------------------------------------
# GET MATCHES BY JOB
# --------------------------------------------------

@router.get(
    "/",
    response_model=MatchingListResponse,
)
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


# --------------------------------------------------
# RUN JOB PROFILE MATCHING
# --------------------------------------------------

@router.post(
    "/jobs/{job_id}/run",
    status_code=status.HTTP_200_OK,
)
async def run_job_matching(
    job_id: UUID,
    top_k: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    service = MatchingService(db)

    try:
        result = await service.match_job(
            job_id=job_id,
            profile_top_k=top_k,
        )

        await db.commit()

        return result

    except MatchingError as exc:
        await db.rollback()

        message = str(exc)

        status_code = (
            status.HTTP_404_NOT_FOUND
            if message == "Job not found"
            else status.HTTP_400_BAD_REQUEST
        )

        raise HTTPException(
            status_code=status_code,
            detail=message,
        )

    except Exception:
        await db.rollback()

        logger.exception(
            "Failed to run profile matching for job %s",
            job_id,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Job profile matching failed.",
        )


# --------------------------------------------------
# GET MATCH BY ID
# --------------------------------------------------

@router.get(
    "/{match_id}",
    response_model=MatchingResponse,
)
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


# --------------------------------------------------
# UPDATE MATCH
# --------------------------------------------------

# @router.patch(
#     "/{match_id}",
#     response_model=MatchingResponse,
# )
# async def update_match(
#     match_id: UUID,
#     payload: MatchingUpdate,
#     db: AsyncSession = Depends(get_db),
# ):
#     service = MatchingService(db)

#     match = await service.get_match_by_id(match_id)

#     if not match:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail="Matching result not found",
#         )

#     try:
#         update_data = payload.model_dump(
#             mode="json",
#             exclude_unset=True,
#         )

#         match = await service.update_match(
#             match,
#             update_data,
#         )

#         await db.commit()

#         match = await service.get_match_by_id(match_id)

#         return match

#     except Exception:
#         await db.rollback()

#         logger.exception(
#             "Failed to update match %s",
#             match_id,
#         )

#         raise HTTPException(
#             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             detail="Failed to update matching result.",
#         )


# --------------------------------------------------
# DELETE MATCH
# --------------------------------------------------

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

    try:
        await service.delete_match(match)

        await db.commit()

        return None

    except Exception:
        await db.rollback()

        logger.exception(
            "Failed to delete match %s",
            match_id,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete matching result.",
        )
