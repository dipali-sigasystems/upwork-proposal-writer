from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.profile_repository import ProfileRepository
from app.schemas.profile import ProfileCreate, ProfileUpdate
from app.services.embedding_service import (
    EmbeddingService,
    build_profile_text,
)


class ProfileService:

    def __init__(self, db: AsyncSession):
        self.repository = ProfileRepository(db)
        self.embedding_service = EmbeddingService(db)

    async def create_profile(self, payload: ProfileCreate):
        data = payload.model_dump(mode="json")
        profile = await self.repository.create(data)
        await self.embedding_service.generate_profile_embedding(profile)
        return profile

    async def get_profile(self, profile_id: UUID):

        return await self.repository.get_by_id(profile_id)

    async def get_profiles(
        self,
        skip: int = 0,
        limit: int = 20,
        active_only: bool = False
    ):

        return await self.repository.get_all(
            skip=skip,
            limit=limit,
            active_only=active_only
        )

    async def update_profile(
        self,
        profile_id: UUID,
        payload: ProfileUpdate
    ):
        profile = await self.repository.get_by_id(profile_id)

        if not profile:
            return None

        previous_embedding_text = build_profile_text(profile)
        data = payload.model_dump(
            exclude_unset=True,
            mode="json"
        )
        updated_profile = await self.repository.update(profile, data)

        if build_profile_text(updated_profile) != previous_embedding_text:
            await self.embedding_service.generate_profile_embedding(
                updated_profile
            )

        return updated_profile

    async def delete_profile(self, profile_id: UUID):

        profile = await self.repository.get_by_id(profile_id)

        if not profile:
            return False

        await self.repository.delete(profile)
        return True