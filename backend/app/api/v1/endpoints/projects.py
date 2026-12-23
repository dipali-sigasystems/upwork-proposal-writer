
"""
Project API router.

Provides endpoints to create, retrieve, update,
and delete projects.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.project import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
)
from app.services.project_service import ProjectService


router = APIRouter(
    prefix="/projects",
    tags=["Projects"],
)


# Create project
@router.post(
    "/",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_project(
    payload: ProjectCreate,
    db: AsyncSession = Depends(get_db),
):
    service = ProjectService(db)
    project = await service.create_project(
        payload.model_dump(mode="json")
    )
    await db.commit()
    await db.refresh(project)
    await db.refresh(project, attribute_names=["skills"])
    return project


# Get all projects
@router.get(
    "/",
    response_model=list[ProjectResponse],
)
async def get_projects(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    profile_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
):
    service = ProjectService(db)

    return await service.get_projects(
        skip=skip,
        limit=limit,
        profile_id=profile_id,
    )


# Get project by ID
@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
)
async def get_project(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    service = ProjectService(db)

    return await service.get_project(project_id)


# Update project
@router.patch(
    "/{project_id}",
    response_model=ProjectResponse,
)
async def update_project(
    project_id: UUID,
    payload: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
):
    service = ProjectService(db)
    project = await service.update_project(
        project_id,
        payload.model_dump(
            mode="json",
            exclude_unset=True,
        ),
    )
    await db.commit()
    await db.refresh(project)
    await db.refresh(project, attribute_names=["skills"])
    return project


# Delete project
@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_project(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    service = ProjectService(db)
    await service.delete_project(project_id)
    await db.commit()
    return None
