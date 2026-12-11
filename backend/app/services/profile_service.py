from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.profile_repository import ProfileRepository
from app.schemas.profile import ProfileCreate, ProfileUpdate


class ProfileService:

    def __init__(self, db: AsyncSession):

        self.repository = ProfileRepository(db)

        self.db = db

    async def create_profile(self, payload: ProfileCreate):

        try:

            data = payload.model_dump(mode="json")

            profile = await self.repository.create(data)

            await self.db.commit()

            await self.db.refresh(profile)

            return profile

        except Exception:

            await self.db.rollback()

            raise

    async def get_profile(self, profile_id: int):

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
        profile_id: int,
        payload: ProfileUpdate
    ):

        profile = await self.repository.get_by_id(profile_id)

        if not profile:
            return None

        try:

            data = payload.model_dump(
                exclude_unset=True,
                mode="json"
            )

            profile = await self.repository.update(
                profile,
                data
            )

            await self.db.commit()

            await self.db.refresh(profile)

            return profile

        except Exception:

            await self.db.rollback()

            raise

    async def delete_profile(self, profile_id: int):

        profile = await self.repository.get_by_id(profile_id)

        if not profile:
            return False

        try:

            await self.repository.delete(profile)

            await self.db.commit()

            return True

        except Exception:

            await self.db.rollback()

            raise