
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.portfolio_repository import PortfolioRepository
from app.repositories.profile_repository import ProfileRepository


class PortfolioService:

    def __init__(self, db: AsyncSession):
        self.db = db
        self.portfolio_repository = PortfolioRepository(db)
        self.profile_repository = ProfileRepository(db)

    # Create project
    async def create_project(self, data: dict):

        try:
            profile_id = data.get("profile_id")

            # Check whether profile exists
            profile = await self.profile_repository.get_by_id(profile_id)

            if not profile:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Profile not found",
                )

            project = await self.portfolio_repository.create(data)

            await self.db.commit()

            return await self.portfolio_repository.get_by_id(project.id)

        except Exception:
            await self.db.rollback()
            raise

    # Get project by ID
    async def get_project(self, project_id: UUID):

        project = await self.portfolio_repository.get_by_id(project_id)

        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found",
            )

        return project

    # Get all projects
    async def get_projects(
        self,
        skip: int = 0,
        limit: int = 20,
        profile_id: UUID | None = None,
    ):

        return await self.portfolio_repository.get_all(
            skip=skip,
            limit=limit,
            profile_id=profile_id,
        )

    # Update project
    async def update_project(
        self,
        project_id: UUID,
        data: dict,
    ):

        project = await self.get_project(project_id)

        try:
            updated_project = await self.portfolio_repository.update(
                project,
                data,
            )

            await self.db.commit()

            return await self.portfolio_repository.get_by_id(
                updated_project.id
            )

        except Exception:
            await self.db.rollback()
            raise

    # Delete project
    async def delete_project(self, project_id: UUID):

        project = await self.get_project(project_id)

        try:
            await self.portfolio_repository.delete(project)

            await self.db.commit()

        except Exception:
            await self.db.rollback()
            raise
