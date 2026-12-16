
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.portfolio import Project
from app.models.skill import Skill
from sqlalchemy.orm import selectinload

class PortfolioRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    # Find existing skills or create missing skills
    async def _get_or_create_skills(
        self,
        skill_names: list[str],
    ) -> list[Skill]:

        # Remove empty names and duplicates while preserving order
        skill_names = list(
            dict.fromkeys(
                name.strip()
                for name in skill_names
                if name and name.strip()
            )
        )

        if not skill_names:
            return []

        query = select(Skill).where(
            Skill.name.in_(skill_names)
        )

        result = await self.db.execute(query)
        existing_skills = result.scalars().all()

        skills_by_name = {
            skill.name: skill
            for skill in existing_skills
        }

        for name in skill_names:
            if name not in skills_by_name:
                skill = Skill(name=name)

                self.db.add(skill)
                skills_by_name[name] = skill

        await self.db.flush()

        return [
            skills_by_name[name]
            for name in skill_names
        ]

    # Create a project
    async def create(self, data: dict) -> Project:

        data = data.copy()

        skill_names = data.pop("skills", [])

        project = Project(**data)

        project.skills = await self._get_or_create_skills(
            skill_names
        )

        self.db.add(project)

        await self.db.flush()

        return project

    # Get project by ID
    async def get_by_id(
        self,
        project_id: UUID,
    ) -> Project | None:
        query = (
            select(Project)
            .options(selectinload(Project.skills))
            .where(Project.id == project_id)
        )

        result = await self.db.execute(query)

        return result.scalar_one_or_none()

    # Get all projects
    async def get_all(
        self,
        skip: int = 0,
        limit: int = 20,
        profile_id: UUID | None = None,
    ) -> list[Project]:
        query = (
            select(Project)
            .options(selectinload(Project.skills))
        )

        if profile_id is not None:
            query = query.where(Project.profile_id == profile_id)

        query = (
            query
            .order_by(Project.created_at.desc())
            .offset(skip)
            .limit(limit)
        )

        result = await self.db.execute(query)

        return list(result.scalars().all())

    # Update project
    async def update(
        self,
        project: Project,
        data: dict,
    ) -> Project:

        data = data.copy()

        if "skills" in data:
            skill_names = data.pop("skills")

            project.skills = await self._get_or_create_skills(
                skill_names
            )

        for key, value in data.items():
            setattr(project, key, value)

        await self.db.flush()

        return project

    # Delete project
    async def delete(self, project: Project) -> None:

        await self.db.delete(project)

        await self.db.flush()
