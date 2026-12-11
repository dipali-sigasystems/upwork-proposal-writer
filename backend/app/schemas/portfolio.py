
from typing import Optional, List
from pydantic import Field, HttpUrl
from .common import BaseSchema, TimestampSchema


class PortfolioBase(BaseSchema):
    title: str = Field(..., min_length=2, max_length=250)
    description: str
    project_url: Optional[HttpUrl] = None
    thumbnail_url: Optional[HttpUrl] = None
    role: Optional[str] = None
    project_type: Optional[str] = None
    industry: Optional[str] = None
    technologies: List[str] = []
    skills: List[str] = []
    key_features: List[str] = []
    is_featured: bool = False


class PortfolioCreate(PortfolioBase):
    profile_id: int


class PortfolioUpdate(BaseSchema):
    title: Optional[str] = None
    description: Optional[str] = None
    project_url: Optional[HttpUrl] = None
    thumbnail_url: Optional[HttpUrl] = None
    role: Optional[str] = None
    project_type: Optional[str] = None
    industry: Optional[str] = None
    technologies: Optional[List[str]] = None
    skills: Optional[List[str]] = None
    key_features: Optional[List[str]] = None
    is_featured: Optional[bool] = None


class PortfolioResponse(PortfolioBase, TimestampSchema):
    id: int
    profile_id: int


class PortfolioListResponse(BaseSchema):
    items: List[PortfolioResponse]
    total: int
