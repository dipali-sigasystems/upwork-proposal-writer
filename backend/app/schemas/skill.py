
from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SkillCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    category: str | None = Field(default=None, max_length=100)
    description: str | None = None


class SkillUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    category: str | None = Field(default=None, max_length=100)
    description: str | None = None


class SkillResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    category: str | None
    description: str | None
    created_at: datetime
    updated_at: datetime


class SkillAssignment(BaseModel):
    skill_ids: list[UUID] = Field(min_length=1)


class SkillListResponse(BaseModel):
    items: list[SkillResponse]
    total: int
