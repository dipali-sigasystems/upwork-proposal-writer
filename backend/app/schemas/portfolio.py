from datetime import datetime
from typing import List, Optional, Any

from pydantic import BaseModel, Field, field_validator



class PortfolioProjectCreate(BaseModel):
    """Clean schema for creating a portfolio project matching exact native Upwork fields with strict validation."""
    profile_id: str = Field(..., description="UUID of the parent freelancer profile")
    title: str = Field(..., min_length=3, max_length=200, description="Project title")
    role: Optional[str] = Field(default="", max_length=120, description="Freelancer role (e.g. N8N Expert for AI Automation)")
    project_description: str = Field(..., min_length=10, max_length=5000, description="Full project description")
    skills: List[str] = Field(default_factory=list, description="Skills and deliverables")
    project_overview: Optional[str] = Field(default="", max_length=5000, description="Detailed project overview")
    related_builds: Optional[str] = Field(default="", max_length=1000, description="Related builds & tools (e.g. ChatGPT, Claude, Airtable, Zapier)")
    live_url: Optional[str] = Field(default="", max_length=500, description="Project link or demo URL")

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        cleaned = v.strip() if v else ""
        if len(cleaned) < 3:
            raise ValueError("Project title must be at least 3 characters long.")
        if len(cleaned) > 200:
            raise ValueError("Project title cannot exceed 200 characters.")
        return cleaned

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: Optional[str]) -> str:
        cleaned = v.strip() if v else ""
        if len(cleaned) > 120:
            raise ValueError("Role cannot exceed 120 characters.")
        return cleaned

    @field_validator("project_description")
    @classmethod
    def validate_project_description(cls, v: str) -> str:
        cleaned = v.strip() if v else ""
        if len(cleaned) < 10:
            raise ValueError("Project description must be at least 10 characters long.")
        if len(cleaned) > 5000:
            raise ValueError("Project description cannot exceed 5000 characters.")
        return cleaned

    @field_validator("skills", check_fields=False)
    @classmethod
    def validate_skills(cls, v: List[str]) -> List[str]:
        cleaned_skills = []
        for s in v:
            item = s.strip()
            if item and item not in cleaned_skills:
                if len(item) > 80:
                    item = item[:80]
                cleaned_skills.append(item)
        return cleaned_skills[:30]

    @field_validator("project_overview")
    @classmethod
    def validate_project_overview(cls, v: Optional[str]) -> str:
        cleaned = v.strip() if v else ""
        if len(cleaned) > 5000:
            raise ValueError("Project overview cannot exceed 5000 characters.")
        return cleaned

    @field_validator("related_builds")
    @classmethod
    def validate_related_builds(cls, v: Optional[str]) -> str:
        cleaned = v.strip() if v else ""
        if len(cleaned) > 1000:
            raise ValueError("Related builds cannot exceed 1000 characters.")
        return cleaned

    @field_validator("live_url")
    @classmethod
    def validate_live_url(cls, v: Optional[str]) -> str:
        if not v:
            return ""
        cleaned = v.strip()
        if cleaned:
            if not (cleaned.startswith("http://") or cleaned.startswith("https://")):
                cleaned = "https://" + cleaned
            if len(cleaned) > 500:
                raise ValueError("URL cannot exceed 500 characters.")
        return cleaned


class PortfolioProjectUpdate(BaseModel):
    """Clean schema for updating an existing portfolio project with validation."""
    title: Optional[str] = Field(default=None, max_length=200)
    role: Optional[str] = Field(default=None, max_length=120)
    project_description: Optional[str] = Field(default=None, max_length=5000)
    skills: Optional[List[str]] = None
    project_overview: Optional[str] = Field(default=None, max_length=5000)

class PortfolioProjectResponse(BaseModel):
    """Schema for returning a portfolio project, including older imported records."""
    id: str = Field(..., description="Unique portfolio project UUID")
    profile_id: str
    title: str
    role: Optional[str] = ""
    project_description: Optional[str] = None
    skills: List[str] = Field(default_factory=list)
    project_overview: Optional[str] = ""
    related_builds: Optional[str] = ""
    live_url: Optional[str] = ""
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    similarity: Optional[float] = None

    @field_validator("created_at", "updated_at", mode="before")
    @classmethod
    def empty_str_to_none(cls, v: Any) -> Optional[datetime]:
        if isinstance(v, str) and not v.strip():
            return None
        return v

    @field_validator("project_description", mode="before")
    @classmethod
    def desc_default(cls, v: Any) -> Optional[str]:
        if v is None or (isinstance(v, str) and not v.strip()):
            return None
        return v