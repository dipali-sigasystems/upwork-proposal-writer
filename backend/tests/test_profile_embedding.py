
import sys
import asyncio
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

# Windows async PostgreSQL compatibility
if sys.platform == "win32":
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.session import AsyncSessionLocal
from app.models.profile import Profile
from app.services.embedding_service import EmbeddingService


async def main():

    async with AsyncSessionLocal() as db:

        # Explicitly load profile skills
        result = await db.execute(
            select(Profile)
            .options(selectinload(Profile.skills))
            .limit(1)
        )

        profile = result.scalar_one_or_none()

        if profile is None:
            print("No profile found.")
            return

        print("Profile found:", profile.id)
        print("Skills loaded:", len(profile.skills))

        service = EmbeddingService(db)

        embedding = await service.generate_profile_embedding(
            profile
        )

        await db.commit()
        
        saved_embedding = await service.repository.get_profile_embedding(profile.id)
        
        print("Retrieved dimensions:", len(saved_embedding))
        print("Embedding retrieved successfully!")

        print("Profile ID:", profile.id)
        print("Embedding dimensions:", len(embedding))
        print("Embedding saved successfully!")


if __name__ == "__main__":
    asyncio.run(main())
