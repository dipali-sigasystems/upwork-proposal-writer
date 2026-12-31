
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.skill import Skill
from app.models.profile import Profile
from app.models.project import Project


class SkillRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, data: dict) -> Skill:
        skill = Skill(**data)
        self.db.add(skill)
        await self.db.flush()
        return skill

    async def get_by_id(self, skill_id: UUID):
        result = await self.db.execute(
            select(Skill).where(Skill.id == skill_id)
        )
        return result.scalar_one_or_none()

    async def get_by_name(self, name: str):
        result = await self.db.execute(
            select(Skill).where(func.lower(Skill.name) == name.lower())
        )
        return result.scalar_one_or_none()

    async def get_all(self, skip=0, limit=100):
        result = await self.db.execute(
            select(Skill)
            .order_by(Skill.name)
            .offset(skip)
            .limit(limit)
        )

        skills = list(result.scalars().all())

        count_result = await self.db.execute(
            select(func.count()).select_from(Skill)
        )

        return skills, count_result.scalar_one()

    async def update(self, skill, data: dict):
        for key, value in data.items():
            setattr(skill, key, value)

        await self.db.flush()
        return skill

    async def delete(self, skill):
        await self.db.delete(skill)
        await self.db.flush()

    async def assign_to_profile(self, profile_id: UUID, skill_ids: list[UUID]):
        result = await self.db.execute(
            select(Profile)
            .options(selectinload(Profile.skills))
            .where(Profile.id == profile_id)
        )

        profile = result.scalar_one_or_none()

        if profile is None:
            return None

        result = await self.db.execute(
            select(Skill).where(Skill.id.in_(skill_ids))
        )

        skills = list(result.scalars().all())

        if len({skill.id for skill in skills}) != len(set(skill_ids)):
            raise ValueError("One or more skill IDs do not exist.")

        existing_ids = {skill.id for skill in profile.skills}

        for skill in skills:
            if skill.id not in existing_ids:
                profile.skills.append(skill)

        await self.db.flush()
        return profile

    async def assign_to_project(self, project_id: UUID, skill_ids: list[UUID]):
        result = await self.db.execute(
            select(Project)
            .options(selectinload(Project.skills))
            .where(Project.id == project_id)
        )

        project = result.scalar_one_or_none()

        if project is None:
            return None

        result = await self.db.execute(
            select(Skill).where(Skill.id.in_(skill_ids))
        )

        skills = list(result.scalars().all())

        if len({skill.id for skill in skills}) != len(set(skill_ids)):
            raise ValueError("One or more skill IDs do not exist.")

        existing_ids = {skill.id for skill in project.skills}

        for skill in skills:
            if skill.id not in existing_ids:
                project.skills.append(skill)

        await self.db.flush()
        return project