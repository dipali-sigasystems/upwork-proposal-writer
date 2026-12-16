
"""
Portfolio API Router.

Provides endpoints to create, retrieve, update,
and delete portfolio projects.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.portfolio import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
)
from app.services.portfolio_service import PortfolioService


router = APIRouter(
    prefix="/portfolios",
    tags=["Portfolios"],
)


# Create portfolio project
@router.post(
    "/",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_portfolio(
    payload: ProjectCreate,
    db: AsyncSession = Depends(get_db),
):
    service = PortfolioService(db)

    return await service.create_project(
        payload.model_dump(mode="json")
    )


# Get all portfolio projects
@router.get(
    "/",
    response_model=list[ProjectResponse],
)
async def get_all(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    profile_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
):
    service = PortfolioService(db)

    return await service.get_projects(
        skip=skip,
        limit=limit,
        profile_id=profile_id,
    )


# Get portfolio project by ID
@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
)
async def get_by_id(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    service = PortfolioService(db)

    return await service.get_project(project_id)


# Update portfolio project
@router.patch(
    "/{project_id}",
    response_model=ProjectResponse,
)
async def update_portfolio(
    project_id: UUID,
    payload: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
):
    service = PortfolioService(db)

    return await service.update_project(
        project_id,
        payload.model_dump(
            mode="json",
            exclude_unset=True,
        ),
    )


# Delete portfolio project
@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_portfolio(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    service = PortfolioService(db)

    await service.delete_project(project_id)

    return None
