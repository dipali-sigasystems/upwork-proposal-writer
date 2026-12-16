
from uuid import UUID
from datetime import datetime

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    HttpUrl,
    field_validator,
)


# Common fields
class ProjectBase(BaseModel):
    title: str = Field(
        ...,
        min_length=2,
        max_length=200,
        description="Portfolio project title",
    )

    role: str = Field(
        ...,
        min_length=2,
        max_length=150,
        description="Freelancer's role in the project",
    )

    project_description: str = Field(
        ...,
        min_length=10,
        description="Detailed description of the project",
    )

    skills: list[str] = Field(
        default_factory=list,
        description="Technologies and skills used in the project",
    )

    live_url: HttpUrl | None = Field(
        default=None,
        description="Live project URL",
    )


# Schema for creating a project
class ProjectCreate(ProjectBase):
    profile_id: UUID


# Schema for updating a project
class ProjectUpdate(BaseModel):
    title: str | None = Field(
        default=None,
        min_length=2,
        max_length=200,
    )

    role: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )

    project_description: str | None = Field(
        default=None,
        min_length=10,
    )

    skills: list[str] | None = None

    live_url: HttpUrl | None = None


# Schema for API response
class ProjectResponse(ProjectBase):

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    profile_id: UUID
    created_at: datetime
    updated_at: datetime

    @field_validator("skills", mode="before")
    @classmethod
    def extract_skill_names(cls, skills):
        return [
            skill if isinstance(skill, str) else skill.name
            for skill in (skills or [])
        ]
