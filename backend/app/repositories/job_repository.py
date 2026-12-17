
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import Job


class JobRepository:
    """Handles database operations for jobs."""

    def __init__(self, db: AsyncSession):
        self.db = db

    # Create a job
    async def create(self, data: dict) -> Job:
        job = Job(**data)

        self.db.add(job)
        await self.db.flush()
        await self.db.refresh(job)

        return job

    # Get a job by ID
    async def get_by_id(self, job_id: UUID) -> Job | None:
        result = await self.db.execute(
            select(Job).where(Job.id == job_id)
        )
        return result.scalar_one_or_none()

    # Get all jobs with pagination
    async def get_all(
        self,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[Job], int]:

        result = await self.db.execute(
            select(Job)
            .order_by(Job.created_at.desc())
            .offset(skip)
            .limit(limit)
        )

        jobs = list(result.scalars().all())

        count_result = await self.db.execute(
            select(func.count()).select_from(Job)
        )
        total = count_result.scalar_one()

        return jobs, total

    # Update a job
    async def update(self, job: Job, data: dict) -> Job:
        for key, value in data.items():
            setattr(job, key, value)

        await self.db.flush()
        await self.db.refresh(job)

        return job

    # Delete a job
    async def delete(self, job: Job) -> None:
        await self.db.delete(job)
        await self.db.flush()
