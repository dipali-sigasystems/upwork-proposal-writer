
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.skill_repository import SkillRepository
from app.schemas.skill import (
    SkillCreate,
    SkillUpdate,
    SkillResponse,
    SkillAssignment,
    SkillListResponse,
)

router = APIRouter(prefix="/skills", tags=["Skills"])


@router.post("/", response_model=SkillResponse, status_code=status.HTTP_201_CREATED)
async def create_skill(data: SkillCreate, db: AsyncSession = Depends(get_db)):
    repository = SkillRepository(db)

    existing = await repository.get_by_name(data.name.strip())
    if existing:
        raise HTTPException(409, "Skill already exists.")

    try:
        skill_data = data.model_dump()
        skill_data["name"] = data.name.strip()

        skill = await repository.create(skill_data)
        await db.commit()
        await db.refresh(skill)
        return skill

    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, "Skill already exists.")


@router.get("/", response_model=SkillListResponse)
async def get_skills(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
):
    skills, total = await SkillRepository(db).get_all(skip, limit)
    return {"items": skills, "total": total}


@router.get("/{skill_id}", response_model=SkillResponse)
async def get_skill(skill_id: UUID, db: AsyncSession = Depends(get_db)):
    skill = await SkillRepository(db).get_by_id(skill_id)
    if not skill:
        raise HTTPException(404, "Skill not found.")
    return skill


@router.patch("/{skill_id}", response_model=SkillResponse)
async def update_skill(
    skill_id: UUID,
    data: SkillUpdate,
    db: AsyncSession = Depends(get_db),
):
    repository = SkillRepository(db)
    skill = await repository.get_by_id(skill_id)

    if not skill:
        raise HTTPException(404, "Skill not found.")

    updates = data.model_dump(exclude_unset=True)

    if "name" in updates:
        updates["name"] = updates["name"].strip()
        if not updates["name"]:
            raise HTTPException(422, "Skill name cannot be empty.")

        existing = await repository.get_by_name(updates["name"])
        if existing and existing.id != skill_id:
            raise HTTPException(409, "Skill name already exists.")

    try:
        skill = await repository.update(skill, updates)
        await db.commit()
        await db.refresh(skill)
        return skill

    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, "Skill name already exists.")


@router.delete("/{skill_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_skill(skill_id: UUID, db: AsyncSession = Depends(get_db)):
    repository = SkillRepository(db)
    skill = await repository.get_by_id(skill_id)

    if not skill:
        raise HTTPException(404, "Skill not found.")

    await repository.delete(skill)
    await db.commit()


@router.post("/profiles/{profile_id}")
async def assign_skills_to_profile(
    profile_id: UUID,
    data: SkillAssignment,
    db: AsyncSession = Depends(get_db),
):
    try:
        profile = await SkillRepository(db).assign_to_profile(
            profile_id, data.skill_ids
        )

        if not profile:
            raise HTTPException(404, "Profile not found.")

        await db.commit()

        return {
            "message": "Skills assigned to profile successfully.",
            "profile_id": profile.id,
            "skills": [{"id": s.id, "name": s.name} for s in profile.skills],
        }

    except ValueError as exc:
        await db.rollback()
        raise HTTPException(400, str(exc))


@router.post("/projects/{project_id}")
async def assign_skills_to_project(
    project_id: UUID,
    data: SkillAssignment,
    db: AsyncSession = Depends(get_db),
):
    try:
        project = await SkillRepository(db).assign_to_project(
            project_id, data.skill_ids
        )

        if not project:
            raise HTTPException(404, "Project not found.")

        await db.commit()

        return {
            "message": "Skills assigned to project successfully.",
            "project_id": project.id,
            "skills": [{"id": s.id, "name": s.name} for s in project.skills],
        }

    except ValueError as exc:
        await db.rollback()
        raise HTTPException(400, str(exc))