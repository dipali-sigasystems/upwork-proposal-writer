from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    field_validator,
    model_validator,
)


class ProfileCreate(BaseModel):

    name: Annotated[str, Field(min_length=1, max_length=150)]

    title: Annotated[str, Field(min_length=1, max_length=255)]

    overview: Annotated[str, Field(min_length=1)]

    hourly_rate: float | None = Field(default=None, ge=0)

    currency: str = Field(default="USD", min_length=3, max_length=3)

    profile_url: HttpUrl | None = None

    skills: list[str] = Field(default_factory=list)

    is_active: bool = True

    @field_validator("name", "title", "overview")
    @classmethod
    def validate_required_strings(cls, value: str) -> str:

        value = value.strip()

        if not value:
            raise ValueError("Field cannot be empty")

        return value

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str) -> str:

        return value.strip().upper()

    @field_validator("skills")
    @classmethod
    def validate_skills(cls, value: list[str]) -> list[str]:

        return list(dict.fromkeys(
            skill.strip()
            for skill in value
            if skill.strip()
        ))


class ProfileUpdate(BaseModel):

    name: Annotated[str | None, Field(min_length=1, max_length=150)] = None

    title: Annotated[str | None, Field(min_length=1, max_length=255)] = None

    overview: str | None = None

    hourly_rate: float | None = Field(default=None, ge=0)

    currency: str | None = Field(default=None, min_length=3, max_length=3)

    profile_url: HttpUrl | None = None

    skills: list[str] | None = None

    is_active: bool | None = None

    @field_validator("name", "title", "overview")
    @classmethod
    def validate_strings(cls, value):

        if value is None:
            return value

        value = value.strip()

        if not value:
            raise ValueError("Field cannot be empty")

        return value

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value):

        if value is None:
            return value

        return value.strip().upper()

    @field_validator("skills")
    @classmethod
    def validate_skills(cls, value):

        if value is None:
            return value

        return list(dict.fromkeys(
            skill.strip()
            for skill in value
            if skill.strip()
        ))

    @model_validator(mode="after")
    def validate_update(self):

        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")

        non_nullable_fields = {
            "name",
            "title",
            "overview",
            "currency",
            "skills",
            "is_active",
        }

        for field in non_nullable_fields:

            if (
                field in self.model_fields_set
                and getattr(self, field) is None
            ):
                raise ValueError(f"{field} cannot be null")

        return self


class ProfileResponse(BaseModel):

    id: UUID

    name: str

    title: str

    overview: str

    hourly_rate: float | None

    currency: str

    profile_url: str | None

    skills: list[str]

    is_active: bool

    created_at: datetime

    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

    @field_validator("skills", mode="before")
    @classmethod
    def serialize_skills(cls, value):
        if not isinstance(value, list):
            return value

        return [
            skill if isinstance(skill, str) else getattr(skill, "name", skill)
            for skill in value
        ]