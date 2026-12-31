
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.matching_repository import MatchingRepository
from app.services.matching_service import MatchingService, MatchingError


router = APIRouter(
    prefix="/matches",
    tags=["Matching"],
)


@router.post(
    "/jobs/{job_id}/run",
    status_code=status.HTTP_200_OK,
)
async def run_job_matching(
    job_id: UUID,
    top_k: int = Query(10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """
    Generate profile matches with each profile's portfolio evaluation.
    """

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

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    except Exception:
        await db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate job matches.",
        )


@router.get(
    "/jobs/{job_id}",
    status_code=status.HTTP_200_OK,
)
async def get_job_matches(
    job_id: UUID,
    match_type: str | None = Query(
        None,
        pattern="^(profile|project)$",
    ),
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve saved matching results for a job.
    """

    from app.models.enums import MatchType

    repository = MatchingRepository(db)

    selected_type = MatchType(match_type) if match_type else None

    matches = await repository.get_job_matches(
        job_id=job_id,
        match_type=selected_type,
    )

    return {
        "job_id": job_id,
        "total": len(matches),
        "matches": matches,
    }
