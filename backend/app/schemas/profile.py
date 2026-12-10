from datetime import datetime
from typing import List, Optional, Any, Dict

from pydantic import BaseModel, Field, field_validator



class PortfolioItem(BaseModel):
    """Schema representing an individual portfolio project highlight."""
    title: str = Field(..., min_length=1, max_length=200, description="Title of the project")
    description: str = Field(..., min_length=1, description="Brief summary of challenges solved and results")
    tech_stack: List[str] = Field(default_factory=list, description="Technologies and libraries used")
    link: Optional[str] = Field(default=None, description="Optional live demo or repository URL")


class ProfileBase(BaseModel):
    """Base schema containing shared attributes for freelancer profiles."""
    name: str = Field(..., min_length=1, max_length=120, description="Full name of the freelancer")
    title: str = Field(..., min_length=1, max_length=200, description="Upwork professional headline")
    hourly_rate: float = Field(default=0.0, ge=0.0, description="Hourly rate in USD")
    bio: str = Field(..., min_length=10, description="Full professional overview/bio")
    skills: List[str] = Field(default_factory=list, description="List of technical and domain skills")
    
    # ── Real Upwork Profile Parameters ───────────────────────────────────────
    location: Optional[str] = Field(default="", description="City, Country (e.g. Sangli, India)")
    agency: Optional[str] = Field(default="", description="Associated Agency (e.g. SiGa Systems)")
    job_success_score: Optional[str] = Field(default="", description="Job Success Score (e.g. 100% Job Success)")
    total_earnings: Optional[str] = Field(default="", description="Total Upwork earnings (e.g. $100+)")
    total_jobs: Optional[int] = Field(default=0, description="Total completed Upwork jobs")
    total_hours: Optional[str] = Field(default="", description="Total hours worked on Upwork")
    availability: Optional[str] = Field(default="", description="Availability (e.g. More than 30 hrs/week)")
    availability_status: Optional[str] = Field(default="available", description="Status: available, busy, unavailable")
    specialized_role: Optional[str] = Field(default="", description="Specialized role category e.g. AI Automation, Full Stack Web, Cloud & DevOps")
    response_time: Optional[str] = Field(default="", description="Average response time (e.g. 0-4 hours)")
    languages: List[str] = Field(default_factory=list, description="Languages spoken and proficiency")
    working_style: List[str] = Field(default_factory=list, description="Working style tags (e.g. Clear Communicator)")
    badges: List[str] = Field(default_factory=list, description="Profile badges (e.g. Top Rated Plus, ID Verified)")
    education: List[Dict[str, Any]] = Field(default_factory=list, description="Education history")
    certifications: List[Dict[str, Any]] = Field(default_factory=list, description="Verified certifications")
    work_history: List[Dict[str, Any]] = Field(default_factory=list, description="Upwork project work history")
    employment_history: List[Dict[str, Any]] = Field(default_factory=list, description="Employment & leadership history")
    testimonials: List[Dict[str, Any]] = Field(default_factory=list, description="Client endorsements and testimonials")
    portfolio_items: List[Dict[str, Any]] = Field(default_factory=list, description="Portfolio projects")
    past_proposals: List[str] = Field(default_factory=list, description="Past winning proposals for style adaptation")
    experience_summary: Optional[str] = Field(default="", description="Summary of past experience and domain depth")

    @field_validator("skills", mode="before")
    @classmethod
    def clean_skills(cls, v: Any) -> List[str]:
        """Ensures skills are trimmed and non-empty strings."""
        if isinstance(v, list):
            return [str(s).strip() for s in v if str(s).strip()]
        return []


class ProfileCreate(ProfileBase):
    """Schema for registering a new freelancer profile."""
    pass


class ProfileUpdate(BaseModel):
    """Schema for updating an existing profile. All fields are optional."""
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    hourly_rate: Optional[float] = Field(default=None, ge=0.0)
    bio: Optional[str] = Field(default=None, min_length=10)
    skills: Optional[List[str]] = None
    location: Optional[str] = None
    agency: Optional[str] = None
    job_success_score: Optional[str] = None
    total_earnings: Optional[str] = None
    total_jobs: Optional[int] = None
    total_hours: Optional[str] = None
    availability: Optional[str] = None
    availability_status: Optional[str] = None
    specialized_role: Optional[str] = None
    response_time: Optional[str] = None
    languages: Optional[List[str]] = None
    working_style: Optional[List[str]] = None
    badges: Optional[List[str]] = None
    education: Optional[List[Dict[str, Any]]] = None
    certifications: Optional[List[Dict[str, Any]]] = None
    work_history: Optional[List[Dict[str, Any]]] = None
    employment_history: Optional[List[Dict[str, Any]]] = None
    testimonials: Optional[List[Dict[str, Any]]] = None
    portfolio_items: Optional[List[Dict[str, Any]]] = None
    past_proposals: Optional[List[str]] = None
    experience_summary: Optional[str] = None


class ProfileResponse(ProfileBase):
    """Schema for returning profile details including persistent database metadata."""
    id: str = Field(..., description="Unique profile UUID")
    created_at: Optional[datetime] = Field(default=None, description="Timestamp of profile creation")
    updated_at: Optional[datetime] = Field(default=None, description="Timestamp of latest modification")