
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
from app.services.matching_service import MatchingService


async def main():
    async with AsyncSessionLocal() as db:

        # Fetch a job that already has an embedding
        result = await db.execute(
            select(Job)
            .where(Job.embedding.is_not(None))
            .limit(1)
        )

        job = result.scalar_one_or_none()

        if job is None:
            print("No job with embedding found.")
            return

        print("Job found:", job.id)
        print("Job title:", job.title)

        # Initialize matching service
        service = MatchingService(db)

        # Generate profile and project matches
        matches = await service.match_job(
            job_id=job.id,
            top_k=10,
        )

        await db.commit()

        print("\n========== PROFILE MATCHES ==========")

        for item in matches["profile_matches"]:
            print(
                f"Rank: {item['rank']} | "
                f"Profile ID: {item['profile_id']} | "
                f"Score: {item['score']}"
            )

        print("\n========== PROJECT MATCHES ==========")

        for item in matches["project_matches"]:
            print(
                f"Rank: {item['rank']} | "
                f"Project ID: {item['project_id']} | "
                f"Score: {item['score']}"
            )

        print("\n========== SUMMARY ==========")

        print(
            "Total profile matches:",
            matches["total_profile_matches"],
        )

        print(
            "Total project matches:",
            matches["total_project_matches"],
        )

        print("\nMatching completed successfully!")


if __name__ == "__main__":
    asyncio.run(main())
