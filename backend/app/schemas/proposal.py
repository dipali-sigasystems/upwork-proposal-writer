
from typing import Optional, List
from pydantic import Field
from .common import BaseSchema, TimestampSchema


class ProposalGenerateRequest(BaseSchema):
    job_id: int
    profile_id: Optional[int] = None
    tone: str = "professional"
    length: str = "medium"
    include_portfolio_links: bool = True
    include_questions: bool = True
    additional_instructions: Optional[str] = None


class ProposalUpdate(BaseSchema):
    proposal_text: Optional[str] = None
    tone: Optional[str] = None
    status: Optional[str] = None


class ProposalResponse(BaseSchema, TimestampSchema):
    id: int
    job_id: int
    profile_id: int
    proposal_text: str
    tone: str
    status: str
    selected_portfolio_ids: List[int] = []


class ProposalGenerateResponse(BaseSchema):
    proposal: ProposalResponse
    used_profile: str
    selected_projects: List[str] = []
