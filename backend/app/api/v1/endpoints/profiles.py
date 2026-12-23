from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.profile import (
    ProfileCreate,
    ProfileResponse,
    ProfileUpdate,
)
from app.services.profile_service import ProfileService


router = APIRouter(
    prefix="/profiles",
    tags=["Profiles"]
)


def get_profile_service(
    db: Annotated[AsyncSession, Depends(get_db)]
) -> ProfileService:

    return ProfileService(db)


@router.post(
    "/",
    response_model=ProfileResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_profile(
    payload: ProfileCreate,
    service: Annotated[ProfileService, Depends(get_profile_service)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    profile = await service.create_profile(payload)
    await db.commit()
    await db.refresh(profile)
    await db.refresh(profile, attribute_names=["skills"])
    return profile


@router.get(
    "/",
    response_model=list[ProfileResponse]
)
async def get_profiles(
    service: Annotated[ProfileService, Depends(get_profile_service)],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    active_only: bool = Query(default=False)
):

    return await service.get_profiles(
        skip=skip,
        limit=limit,
        active_only=active_only
    )


@router.get(
    "/{profile_id}",
    response_model=ProfileResponse
)
async def get_profile(
    profile_id: UUID,
    service: ProfileService = Depends(get_profile_service)
):

    profile = await service.get_profile(profile_id)

    if not profile:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found"
        )

    return profile


@router.patch(
    "/{profile_id}",
    response_model=ProfileResponse
)
async def update_profile(
    payload: ProfileUpdate,
    profile_id: UUID,
    service: ProfileService = Depends(get_profile_service),
    db: AsyncSession = Depends(get_db),
):
    profile = await service.update_profile(
        profile_id,
        payload
    )

    if not profile:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found"
        )
    await db.commit()
    await db.refresh(profile)
    await db.refresh(profile, attribute_names=["skills"])
    return profile


@router.delete(
    "/{profile_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
async def delete_profile(
    profile_id: UUID,
    service: ProfileService = Depends(get_profile_service),
    db: AsyncSession = Depends(get_db),
):
    deleted = await service.delete_profile(profile_id)

    if not deleted:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found"
        )
    await db.commit()
    return None