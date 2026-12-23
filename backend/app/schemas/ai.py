
from typing import List, Optional

from pydantic import BaseModel, Field

from .matching import ProfileMatchResponse, PortfolioMatchResponse


class JobAnalysisResponse(BaseModel):
    job_summary: str
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    technologies: List[str] = Field(default_factory=list)
    project_type: Optional[str] = None
    industry: Optional[str] = None
    client_expectations: List[str] = Field(default_factory=list)
    key_requirements: List[str] = Field(default_factory=list)


class AIProfileRankingResponse(BaseModel):
    rankings: List[ProfileMatchResponse]
    explanation: str


class AIPortfolioRankingResponse(BaseModel):
    rankings: List[PortfolioMatchResponse]
    explanation: str


class AIProposalContent(BaseModel):
    opening: str
    relevant_experience: str
    proposed_approach: str
    portfolio_references: List[str] = Field(default_factory=list)
    closing: str
    full_proposal: str
