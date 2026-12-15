
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.profile import Profile
from app.models.skill import Skill


class ProfileRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def _get_or_create_skills(
        self,
        skill_names: list[str]
    ) -> list[Skill]:

        skills = []

        # Normalize and remove duplicate names
        unique_names = {
            name.strip()
            for name in skill_names
            if isinstance(name, str) and name.strip()
        }

        for name in unique_names:

            result = await self.db.execute(
                select(Skill).where(
                    Skill.name.ilike(name)
                )
            )

            skill = result.scalar_one_or_none()

            if skill is None:
                skill = Skill(name=name)
                self.db.add(skill)
                await self.db.flush()

            skills.append(skill)

        return skills

    async def create(self, data: dict) -> Profile:

        data = data.copy()

        # Extract relationship data
        skill_names = data.pop("skills", [])

        # Convert skill strings into Skill objects
        skill_objects = await self._get_or_create_skills(
            skill_names
        )

        # Create profile using mapped column fields only
        profile = Profile(**data)

        # Assign Skill objects to relationship
        profile.skills = skill_objects

        self.db.add(profile)

        await self.db.flush()
        await self.db.refresh(profile)
        await self.db.refresh(profile, attribute_names=["skills"])

        return profile

    async def get_by_id(
        self,
        profile_id: UUID
    ) -> Profile | None:

        query = (
            select(Profile)
            .options(selectinload(Profile.skills))
            .where(Profile.id == profile_id)
        )

        result = await self.db.execute(query)

        return result.scalar_one_or_none()

    async def get_all(
        self,
        skip: int = 0,
        limit: int = 20,
        active_only: bool = False
    ) -> list[Profile]:

        query = select(Profile).options(selectinload(Profile.skills))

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

        data = data.copy()

        # Handle skills separately
        if "skills" in data:
            skill_names = data.pop("skills")

            profile.skills = await self._get_or_create_skills(
                skill_names
            )

        # Update regular Profile columns
        for key, value in data.items():
            setattr(profile, key, value)

        await self.db.flush()
        await self.db.refresh(profile)
        await self.db.refresh(profile, attribute_names=["skills"])

        return profile

    async def delete(self, profile: Profile) -> None:

        await self.db.delete(profile)
        await self.db.flush()
