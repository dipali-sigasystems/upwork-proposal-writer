
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import Job
from app.repositories.job_repository import JobRepository


class JobService:
    """Handles business logic for job management."""

    def __init__(self, db: AsyncSession):
        self.repository = JobRepository(db)

    # Create a job
    async def create_job(self, data: dict) -> Job:
        return await self.repository.create(data)

    # Get a job by ID
    async def get_job_by_id(self, job_id: UUID) -> Job | None:
        return await self.repository.get_by_id(job_id)

    # Get all jobs
    async def get_all_jobs(
        self,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[Job], int]:
        return await self.repository.get_all(skip=skip, limit=limit)

    # Update a job
    async def update_job(self, job: Job, data: dict) -> Job:
        return await self.repository.update(job, data)

    # Delete a job
    async def delete_job(self, job: Job) -> None:
        await self.repository.delete(job)
