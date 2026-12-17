
from uuid import UUID
from datetime import datetime

from pydantic import Field, HttpUrl, ConfigDict

from app.schemas.common import BaseSchema, TimestampSchema
from app.models.enums import ExperienceLevel, JobStatus


class JobCreate(BaseSchema):
    title: str = Field(
        ...,
        min_length=3,
        max_length=300,
    )

    description: str = Field(
        ...,
        min_length=20,
    )

    upwork_job_url: HttpUrl | None = None

    budget_min: float | None = Field(default=None, ge=0)
    budget_max: float | None = Field(default=None, ge=0)

    hourly_rate_min: float | None = Field(default=None, ge=0)
    hourly_rate_max: float | None = Field(default=None, ge=0)

    experience_level: ExperienceLevel | None = None

    project_duration: str | None = Field(
        default=None,
        max_length=100,
    )

    category: str | None = Field(
        default=None,
        max_length=150,
    )


class JobUpdate(BaseSchema):
    title: str | None = Field(
        default=None,
        min_length=3,
        max_length=300,
    )

    description: str | None = Field(
        default=None,
        min_length=20,
    )

    upwork_job_url: HttpUrl | None = None

    budget_min: float | None = Field(default=None, ge=0)
    budget_max: float | None = Field(default=None, ge=0)

    hourly_rate_min: float | None = Field(default=None, ge=0)
    hourly_rate_max: float | None = Field(default=None, ge=0)

    experience_level: ExperienceLevel | None = None

    project_duration: str | None = Field(
        default=None,
        max_length=100,
    )

    category: str | None = Field(
        default=None,
        max_length=150,
    )


class JobResponse(JobCreate, TimestampSchema):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    status: JobStatus


class JobListResponse(BaseSchema):
    items: list[JobResponse]
    total: int
