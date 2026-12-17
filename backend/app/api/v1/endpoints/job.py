
"""
Job API Router.

Provides endpoints to create, retrieve, update,
and delete jobs.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.job import (
    JobCreate,
    JobUpdate,
    JobResponse,
    JobListResponse,
)
from app.services.job_service import JobService


router = APIRouter(
    prefix="/jobs",
    tags=["Jobs"],
)


# Create a job
@router.post(
    "/",
    response_model=JobResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_job(
    payload: JobCreate,
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)

    job_data = payload.model_dump(mode="json", exclude_unset=True)

    job = await service.create_job(job_data)

    await db.commit()
    await db.refresh(job)

    return job


# Get all jobs
@router.get(
    "/",
    response_model=JobListResponse,
)
async def get_all_jobs(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)

    jobs, total = await service.get_all_jobs(
        skip=skip,
        limit=limit,
    )

    return {
        "items": jobs,
        "total": total,
    }


# Get a job by ID
@router.get(
    "/{job_id}",
    response_model=JobResponse,
)
async def get_job_by_id(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)

    job = await service.get_job_by_id(job_id)

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )

    return job


# Update a job
@router.patch(
    "/{job_id}",
    response_model=JobResponse,
)
async def update_job(
    job_id: UUID,
    payload: JobUpdate,
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)

    job = await service.get_job_by_id(job_id)

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )

    update_data = payload.model_dump(
        mode="json",
        exclude_unset=True,
    )

    job = await service.update_job(job, update_data)

    await db.commit()
    await db.refresh(job)

    return job


# Delete a job
@router.delete(
    "/{job_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_job(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)

    job = await service.get_job_by_id(job_id)

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )

    await service.delete_job(job)

    await db.commit()

    return None
