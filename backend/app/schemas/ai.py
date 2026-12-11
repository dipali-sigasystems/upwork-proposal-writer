
from typing import List, Optional
from pydantic import BaseModel, Field
from .matching import ProfileMatchResponse, PortfolioMatchResponse


class JobAnalysisResponse(BaseModel):
    job_summary: str
    required_skills: List[str] = []
    preferred_skills: List[str] = []
    technologies: List[str] = []
    project_type: Optional[str] = None
    industry: Optional[str] = None
    client_expectations: List[str] = []
    key_requirements: List[str] = []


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
    portfolio_references: List[str] = []
    closing: str
    full_proposal: str
