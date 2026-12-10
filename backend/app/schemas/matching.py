from typing import List, Optional, Any, Dict

from pydantic import BaseModel, Field

from app.schemas.profile import ProfileResponse
from app.schemas.evaluation import SkillsMatrix


class AchievementItem(BaseModel):
    """Schema representing a structured measurable achievement or metric."""
    metric: str = Field(..., description="E.g. Speed / Latency, Revenue, Hours Saved")
    value: str = Field(..., description="E.g. 75% faster, $50,000+, 20 hrs/week")
    description: Optional[str] = Field(default="", description="Brief context of the achievement")

class PortfolioMatchRequest(BaseModel):
     """Request payload to find best-matching portfolio projects for an Upwork job."""
     job_title: str = Field(..., min_length=3)
     job_description: str = Field(..., min_length=10)
     profile_id: Optional[str] = Field(default=None, description="Optional target profile filter")
     match_count: int = Field(default=3, ge=1, le=10)


class ProfileMatchResult(BaseModel):
    """Ranked candidate with similarity score and match explanation."""
    profile: "ProfileResponse"
    similarity_percentage: float = Field(..., description="Cosine similarity as percentage")
    matched_skills: List[str] = Field(default_factory=list)
    match_reasons: List[str] = Field(default_factory=list)
    portfolio_similarity: Optional[float] = Field(default=None, description="Best matching portfolio project similarity %")
    top_project: Optional[Dict[str, Any]] = Field(default=None, description="Highest matching project proof")
    skills_matrix: Optional[SkillsMatrix] = Field(default=None, description="Skills coverage matrix")


class MatchResponse(BaseModel):
    """Response containing all ranked matches for a job query."""
    total_profiles: int
    matches: List[ProfileMatchResult]


# JobRequirementInput is the old name used in matcher.py; maps to JobMatchRequest fields
class JobRequirementInput(BaseModel):
    """Request payload for semantic matching (legacy alias)."""
    job_title: str = Field(..., min_length=3, max_length=200)
    job_description: str = Field(..., min_length=10)
    required_skills: List[str] = Field(default_factory=list)
    budget_or_rate: Optional[str] = Field(default=None)
    deadline: Optional[str] = Field(default=None)
    match_count: int = Field(default=5, ge=1, le=20)


class RawUpworkProfileRequest(BaseModel):
    """Schema for parsing raw unformatted text copied from an Upwork profile."""
    raw_text: str = Field(..., min_length=20, description="Raw text copied directly from an Upwork profile page")


class JobMatchRequest(BaseModel):
    """Request payload for matching an Upwork job against stored freelancer profiles."""
    job_title: str = Field(..., min_length=3, max_length=200, description="Upwork job posting title")
    job_description: str = Field(..., min_length=10, description="Full description and client requirements")
    required_skills: List[str] = Field(default_factory=list, description="Explicit skills mentioned in job post")
    budget_or_rate: Optional[str] = Field(default=None, description="Stated budget or hourly range")
    screening_questions: List[str] = Field(default_factory=list, description="Client screening questions")
    match_count: int = Field(default=5, ge=1, le=20, description="Maximum number of candidates to return")


class CandidateMatch(BaseModel):
    """Schema representing a single ranked candidate with similarity score and rationale."""
    profile: ProfileResponse
    similarity_score: float = Field(..., description="Cosine similarity score between 0.0 and 1.0")
    similarity_percentage: int = Field(..., description="Cosine similarity percentage (0 - 100)")
    matched_skills: List[str] = Field(default_factory=list, description="Directly intersecting skills")
    match_reasons: List[str] = Field(default_factory=list, description="Explanation for candidate suitability")


class JobMatchResponse(BaseModel):
    """Response payload containing ranked candidates for a given job requirement."""
    job_title: str
    total_candidates_searched: int
    matches: List[CandidateMatch]
