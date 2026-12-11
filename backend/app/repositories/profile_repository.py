from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.profile import Profile


class ProfileRepository:

    def __init__(self, db: AsyncSession):

        self.db = db

    async def create(self, data: dict) -> Profile:

        profile = Profile(**data)

        self.db.add(profile)

        await self.db.flush()

        await self.db.refresh(profile)

        return profile

    async def get_by_id(self, profile_id: int) -> Profile | None:

        query = select(Profile).where(
            Profile.id == profile_id
        )

        result = await self.db.execute(query)

        return result.scalar_one_or_none()

    async def get_all(
        self,
        skip: int = 0,
        limit: int = 20,
        active_only: bool = False
    ) -> list[Profile]:

        query = select(Profile)

        if active_only:

            query = query.where(
                Profile.is_active.is_(True)
            )

        query = (
            query
            .order_by(Profile.created_at.desc())
            .offset(skip)
            .limit(limit)
        )

        result = await self.db.execute(query)

        return list(result.scalars().all())

    async def update(
        self,
        profile: Profile,
        data: dict
    ) -> Profile:

        for key, value in data.items():

            setattr(profile, key, value)

        await self.db.flush()

        await self.db.refresh(profile)

        return profile

    async def delete(self, profile: Profile) -> None:

        await self.db.delete(profile)

        await self.db.flush()