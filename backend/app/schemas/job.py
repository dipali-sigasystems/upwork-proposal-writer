
from typing import Optional
from pydantic import Field, HttpUrl
from .common import BaseSchema, TimestampSchema


class JobCreate(BaseSchema):
    title: str = Field(..., min_length=3, max_length=300)
    description: str = Field(..., min_length=20)
    job_url: Optional[HttpUrl] = None
    budget_min: Optional[float] = None
    budget_max: Optional[float] = None
    hourly_rate_min: Optional[float] = None
    hourly_rate_max: Optional[float] = None
    experience_level: Optional[str] = None
    project_type: Optional[str] = None
    client_location: Optional[str] = None
    required_skills: list[str] = []


class JobUpdate(BaseSchema):
    title: Optional[str] = None
    description: Optional[str] = None
    job_url: Optional[HttpUrl] = None
    budget_min: Optional[float] = None
    budget_max: Optional[float] = None
    experience_level: Optional[str] = None
    project_type: Optional[str] = None
    required_skills: Optional[list[str]] = None


class JobResponse(JobCreate, TimestampSchema):
    id: int
    status: str = "pending"


class JobListResponse(BaseSchema):
    items: list[JobResponse]
    total: int
