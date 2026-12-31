
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.project_repository import ProjectRepository
from app.repositories.profile_repository import ProfileRepository
from app.services.embedding_service import (
    EmbeddingService,
    build_project_text,
)
from app.schemas.proposal import (
    JobProposalData,
    ProfileProposalData,
    ProjectProposalData,
)


class ProjectService:

    def __init__(self, db: AsyncSession):
        self.project_repository = ProjectRepository(db)
        self.profile_repository = ProfileRepository(db)
        self.embedding_service = EmbeddingService(db)

    # Create project
    async def create_project(self, data: dict):
        profile_id = data.get("profile_id")

        profile = await self.profile_repository.get_by_id(profile_id)

        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Profile not found",
            )

        project = await self.project_repository.create(data)
        await self.embedding_service.generate_project_embedding(project)

        return await self.project_repository.get_by_id(project.id)

    # Get project by ID
    async def get_project(self, project_id: UUID):

        project = await self.project_repository.get_by_id(project_id)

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

        return await self.project_repository.get_all(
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
        previous_embedding_text = build_project_text(
            title=project.title,
            role=project.role,
            project_description=project.project_description,
            skills=project.skills,
        )
        updated_project = await self.project_repository.update(
            project,
            data,
        )

        updated_embedding_text = build_project_text(
            title=updated_project.title,
            role=updated_project.role,
            project_description=updated_project.project_description,
            skills=updated_project.skills,
        )

        if updated_embedding_text != previous_embedding_text:
            await self.embedding_service.generate_project_embedding(
                updated_project
            )

        return await self.project_repository.get_by_id(
            updated_project.id
        )

    # Delete project
    async def delete_project(self, project_id: UUID):
        project = await self.get_project(project_id)
        await self.project_repository.delete(project)
