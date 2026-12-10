from typing import List, Optional, Any, Dict, Literal

from pydantic import BaseModel, Field

from app.schemas.evaluation import ConfidenceAssessment


class ProposalGenerateRequest(BaseModel):
    """Payload for generating an Upwork proposal for a specific candidate and job."""
    profile_id: str = Field(..., description="UUID of the selected candidate profile")
    job_title: str = Field(..., min_length=3, max_length=200, description="Job title")
    job_description: str = Field(..., min_length=10, description="Full job requirements")
    screening_questions: List[str] = Field(default_factory=list, description="Questions asked by client")
    proposal_format: Optional[str] = Field(
        default="problem_solution",
        description="Format: concise, problem_solution, proof_first, question_led, formal, agency"
    )
    tone: Optional[str] = Field(default="confident", description="Tone: confident, consultative, concise, technical, casual")
    budget_or_rate: Optional[str] = Field(
        default=None,
        description="Client stated budget or hourly rate string (e.g. '$45/hr', '$1,500 fixed')"
    )
    deadline: Optional[str] = Field(
        default=None,
        description="Project deadline or delivery timeline (e.g. '2 weeks', 'ASAP')"
    )
    required_skills: List[str] = Field(
        default_factory=list,
        description="Explicitly listed required skills from the job post"
    )


class ScreeningAnswer(BaseModel):
    """Schema representing a structured answer to a client screening question."""
    question: str
    answer: str


class ProposalGenerateResponse(BaseModel):
    """Response containing the synthesized proposal and metadata."""
    proposal_format: Optional[str] = Field(default="problem_solution", description="The proposal format used")
    proposal: str = Field(..., description="Complete tailored cover letter text")
    hook: str = Field(..., description="Opening 1-2 lines optimized for Upwork inbox preview")
    solution_summary: Optional[str] = Field(default=None, description="Brief summary of proposed solution")
    call_to_action: Optional[str] = Field(default=None, description="Closing call to action")
    screening_answers: List[ScreeningAnswer] = Field(default_factory=list, description="Answers to client questions")
    cited_projects: List[Dict[str, Any]] = Field(default_factory=list, description="Top matching portfolio projects cited in proposal")
    model_used: Optional[str] = Field(default=None, description="Identifier of the copywriting model used")
    confidence_assessment: Optional[ConfidenceAssessment] = Field(
        default=None,
        description="Confidence-level assessment, decision recommendation, concerns, and modifications"
    )
    assessment: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Rule-based proposal assessment payload"
    )
    ai_fallback: bool = Field(default=False, description="True if AI call failed and template draft was used")
    ai_error: Optional[str] = Field(default=None, description="Real AI error message when ai_fallback is True")



class ProposalStrategyRequest(BaseModel):
    """Payload to generate a tailored proposal strategy from job & profile match."""
    profile_id: str = Field(..., description="UUID of the freelancer profile")
    job_title: str = Field(..., min_length=3, max_length=200, description="Job title")
    job_description: str = Field(..., min_length=10, description="Full job requirements")
    required_skills: List[str] = Field(default_factory=list)
    budget_or_rate: Optional[str] = Field(default=None)
    deadline: Optional[str] = Field(default=None)


class ProposalStrategyResponse(BaseModel):
    """Recommended proposal strategy, highlights, strengths, and portfolio proof."""
    job_title: str
    freelancer_name: str
    match_score: float
    recommendation: str
    recommended_format: str
    format_reason: str
    key_highlights: List[str] = Field(default_factory=list)
    freelancer_strengths: List[str] = Field(default_factory=list)
    relevant_portfolio_projects: List[Dict[str, Any]] = Field(default_factory=list)
    recommended_approach: List[str] = Field(default_factory=list)
    primary_case_study: Optional[str] = Field(default=None)
    do_not_cite: List[str] = Field(default_factory=list)
    gaps_to_address: List[str] = Field(default_factory=list)
    budget_note: Optional[str] = Field(default=None)
    ai_fallback: bool = Field(default=False, description="True if AI call failed and template draft was used")
    ai_error: Optional[str] = Field(default=None, description="Real AI error message when ai_fallback is True")