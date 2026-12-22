
import sys
import asyncio
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Fix Psycopg event loop issue on Windows
if sys.platform == "win32":
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )

from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.models.job import Job
from app.services.embedding_service import EmbeddingService


async def main():
    async with AsyncSessionLocal() as db:

        # Fetch an existing job
        result = await db.execute(
            select(Job).limit(1)
        )

        job = result.scalar_one_or_none()

        if job is None:
            print("No job found. Please create a job first.")
            return

        print("Job found:", job.id)
        print("Job title:", job.title)

        # Generate and save embedding
        service = EmbeddingService(db)

        embedding = await service.generate_job_embedding(job)

        await db.commit()

        print("Job ID:", job.id)
        print("Embedding dimensions:", len(embedding))
        print("Job embedding saved successfully!")

        # Verify saved embedding
        saved_embedding = await service.repository.get_job_embedding(
            job.id
        )

        if saved_embedding is not None:
            print("Retrieved dimensions:", len(saved_embedding))
            print("Job embedding retrieved successfully!")
        else:
            print("Embedding retrieval failed.")


if __name__ == "__main__":
    asyncio.run(main())
