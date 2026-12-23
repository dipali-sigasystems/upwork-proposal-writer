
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
from sqlalchemy.orm import selectinload

from app.db.session import AsyncSessionLocal
from app.models.project import Project
from app.services.embedding_service import EmbeddingService


async def main():
    async with AsyncSessionLocal() as db:

        # Fetch project and load skills relationship
        result = await db.execute(
            select(Project)
            .options(selectinload(Project.skills))
            .limit(1)
        )

        project = result.scalar_one_or_none()

        if project is None:
            print("No project found. Please create a project first.")
            return

        print("Project found:", project.id)
        print("Project title:", project.title)
        print("Skills loaded:", len(project.skills))

        # Generate and save embedding
        service = EmbeddingService(db)

        embedding = await service.generate_project_embedding(
            project
        )

        await db.commit()

        print("Project ID:", project.id)
        print("Embedding dimensions:", len(embedding))
        print("Project embedding saved successfully!")

        # Verify saved embedding
        saved_embedding = (
            await service.repository.get_project_embedding(
                project.id
            )
        )

        if saved_embedding is not None:
            print(
                "Retrieved dimensions:",
                len(saved_embedding),
            )
            print("Project embedding retrieved successfully!")
        else:
            print("Embedding retrieval failed.")


if __name__ == "__main__":
    asyncio.run(main())
