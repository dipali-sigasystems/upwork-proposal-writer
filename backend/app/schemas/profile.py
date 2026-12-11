
from typing import Optional, List
from pydantic import Field, HttpUrl
from .common import BaseSchema, TimestampSchema


class ProfileBase(BaseSchema):
    name: str = Field(..., min_length=2, max_length=150)
    title: str = Field(..., min_length=2, max_length=250)
    overview: str
    hourly_rate: Optional[float] = Field(None, ge=0)
    profile_url: Optional[HttpUrl] = None
    experience_level: Optional[str] = None
    category: Optional[str] = None
    is_active: bool = True


class ProfileCreate(ProfileBase):
    pass


class ProfileUpdate(BaseSchema):
    name: Optional[str] = None
    title: Optional[str] = None
    overview: Optional[str] = None
    hourly_rate: Optional[float] = None
    profile_url: Optional[HttpUrl] = None
    experience_level: Optional[str] = None
    category: Optional[str] = None
    is_active: Optional[bool] = None


class ProfileResponse(ProfileBase, TimestampSchema):
    id: int
    skills: List[str] = []


class ProfileListResponse(BaseSchema):
    items: List[ProfileResponse]
    total: int
