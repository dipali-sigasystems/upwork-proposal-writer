
from typing import List, Optional
from pydantic import Field
from .common import BaseSchema


class MatchReason(BaseSchema):
    category: str
    reason: str
    score: float = Field(..., ge=0, le=100)


class ProfileMatchResponse(BaseSchema):
    profile_id: int
    profile_name: str
    profile_title: str
    match_score: float = Field(..., ge=0, le=100)
    matching_skills: List[str] = []
    missing_skills: List[str] = []
    reasons: List[MatchReason] = []
    recommendation: Optional[str] = None


class PortfolioMatchResponse(BaseSchema):
    portfolio_id: int
    profile_id: int
    title: str
    match_score: float = Field(..., ge=0, le=100)
    matching_technologies: List[str] = []
    matching_skills: List[str] = []
    relevance_reason: str
    recommended_highlights: List[str] = []


class JobMatchingResponse(BaseSchema):
    job_id: int
    best_profile: Optional[ProfileMatchResponse] = None
    matched_profiles: List[ProfileMatchResponse] = []
    recommended_projects: List[PortfolioMatchResponse] = []
    total_profiles_analyzed: int
    total_projects_analyzed: int
