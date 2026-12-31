
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import Job
from app.repositories.job_repository import JobRepository
from app.services.embedding_service import (
    EmbeddingService,
    build_job_text,
)


class JobService:
    """Handles business logic for job management."""

    def __init__(self, db: AsyncSession):
        self.repository = JobRepository(db)
        self.embedding_service = EmbeddingService(db)

    # Create a job
    async def create_job(self, data: dict) -> Job:
        job = await self.repository.create(data)
        await self.embedding_service.generate_job_embedding(job)
        return job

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
        previous_embedding_text = build_job_text(
            job_title=job.title,
            job_description=job.description,
            category=job.category,
            experience_level=job.experience_level,
            project_duration=job.project_duration,
        )
        updated_job = await self.repository.update(job, data)
        updated_embedding_text = build_job_text(
            job_title=updated_job.title,
            job_description=updated_job.description,
            category=updated_job.category,
            experience_level=updated_job.experience_level,
            project_duration=updated_job.project_duration,
        )

        if updated_embedding_text != previous_embedding_text:
            await self.embedding_service.generate_job_embedding(
                updated_job
            )

        return updated_job

    # Delete a job
    async def delete_job(self, job: Job) -> None:
        await self.repository.delete(job)
