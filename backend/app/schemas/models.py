"""
Data models and schemas for Upwork AI Matcher & Proposal Studio.

Defines Pydantic schemas for data validation, serialization,
and OpenAPI schema generation across API endpoints.
Includes full parameters matching native Upwork freelancer profiles.
"""

from typing import List, Optional, Any, Dict, Literal
from pydantic import BaseModel, Field, field_validator
from datetime import datetime
import uuid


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


# ── Aliases for backward compatibility with matcher.py ───────────────────────
class AchievementItem(BaseModel):
    """Schema representing a structured measurable achievement or metric."""
    metric: str = Field(..., description="E.g. Speed / Latency, Revenue, Hours Saved")
    value: str = Field(..., description="E.g. 75% faster, $50,000+, 20 hrs/week")
    description: Optional[str] = Field(default="", description="Brief context of the achievement")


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

# ---- Suitability Evaluation Models ----
from enum import Enum

class SuitabilityVerdict(str, Enum):
    """Verdict categories based on overall suitability score."""
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"

class BudgetEvaluation(BaseModel):
    """Result of budget compatibility analysis."""
    compatible: bool
    note: Optional[str] = None
    score: float = Field(ge=0, le=100)

class SkillsMatrix(BaseModel):
    """Coverage of required skills by the freelancer, with optional breakdown of score components."""
    required: List[str]
    matched: List[str]
    coverage_percent: float = Field(ge=0, le=100)
    # Optional detailed breakdown of how the overall match score was computed
    breakdown: Optional[Dict[str, float]] = Field(default=None, description="Breakdown of score components (e.g., similarity, skills_match, portfolio)")

class RiskSignal(BaseModel):
    """Detected risk flags for a client or job posting."""
    flag: str
    description: Optional[str] = None

class SuitabilityEvaluation(BaseModel):
    """Aggregated suitability evaluation for a freelancer match."""
    verdict: SuitabilityVerdict = Field(..., description="Overall suitability verdict")
    budget: BudgetEvaluation = Field(..., description="Budget compatibility evaluation")
    skills_matrix: SkillsMatrix = Field(..., description="Skills coverage matrix")
    risk_signals: List[RiskSignal] = Field(default_factory=list, description="Detected client risk flags")
    availability_status: Optional[str] = Field(default=None, description="Availability status string")
    # optional list of skills for any extra processing
    skills: Optional[List[str]] = Field(default=None, description="Additional freelancer skills list")

    """Aggregated suitability evaluation for a freelancer match."""


    @field_validator("skills", check_fields=False)
    @classmethod
    def validate_skills(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        if v is None:
            return None
        cleaned_skills = []
        for s in v:
            item = s.strip()
            if item and item not in cleaned_skills:
                cleaned_skills.append(item[:80])
        return cleaned_skills[:30]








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


class ConfidenceAssessment(BaseModel):
    """Structured assessment of recommendation confidence, potential risks, and modifications."""
    confidence_level: Literal["High", "Medium", "Low"] = Field(
        ...,
        description="Confidence level based on requirement coverage, project fit, and risk factors"
    )
    decision: Literal["Send", "Send with Modifications", "Do Not Send"] = Field(
        ...,
        description="Actionable decision recommendation for this proposal"
    )
    suitability_score: float = Field(
        ...,
        description="Overall suitability score (0-100) calculated by evaluate_freelancer or decision assess"
    )
    fit_score: Optional[float] = Field(
        default=None,
        description="Rule-based fit score (0-100)"
    )
    reasons: List[str] = Field(
        default_factory=list,
        description="Positive signals supporting the recommendation"
    )
    concerns: List[str] = Field(
        default_factory=list,
        description="Specific gaps, low project fit, budget/timeline mismatches, or quality warnings"
    )
    suggested_modifications: List[str] = Field(
        default_factory=list,
        description="Actionable edits when decision is Send with Modifications"
    )
    modifications: List[str] = Field(
        default_factory=list,
        description="Actionable edits alias"
    )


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


class FollowUpGenerateRequest(BaseModel):
    """Payload to generate 48-hour and 5-day follow-up messages."""
    profile_id: str = Field(..., description="UUID of the freelancer profile")
    job_title: str = Field(..., min_length=3, max_length=200, description="Job title")
    job_description: str = Field(..., min_length=10, description="Full job requirements")
    original_proposal: Optional[str] = Field(default="", description="The original proposal text sent to client")
    client_name: Optional[str] = Field(default="", description="Client name if known")
    communication_history: Optional[str] = Field(
        default="",
        description="Previous messages or replies exchanged with the client",
    )
    has_client_reply: bool = Field(
        default=False,
        description="Whether the client has already replied to the proposal or prior message",
    )

    @field_validator("profile_id", "job_title", "job_description")
    @classmethod
    def reject_blank_required_fields(cls, v: str, info) -> str:
        cleaned = (v or "").strip()
        if not cleaned:
            raise ValueError(f"{info.field_name} cannot be blank.")
        if info.field_name == "job_title" and len(cleaned) < 3:
            raise ValueError("job_title must be at least 3 characters.")
        if info.field_name == "job_description" and len(cleaned) < 10:
            raise ValueError("job_description must be at least 10 characters.")
        return cleaned


class FollowUpMessage(BaseModel):
    """Schema representing an individual automated follow-up message."""
    timing_type: Literal["48_hour", "5_day"] = Field(..., description="Timing of the message")
    timing_label: str = Field(..., description="Human-readable timing label")
    subject_hint: str = Field(..., description="Suggested subject or opening trigger")
    message: str = Field(..., description="Complete ready-to-paste follow-up text")
    strategy_note: str = Field(..., description="Strategic explanation for this message")
    key_talking_points: List[str] = Field(default_factory=list, description="Key value-add points included")


class FollowUpGenerateResponse(BaseModel):
    """Response containing the generated follow-up sequence."""
    job_title: str
    freelancer_name: str
    messages: List[FollowUpMessage] = Field(default_factory=list)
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


# class SystemHealthResponse(BaseModel):
#     """Response schema for the /api/health endpoint."""
#     status: str = Field(..., description="Overall system status")
#     supabase_connected: bool = Field(..., description="Whether Supabase is reachable")
#     supabase_url_configured: bool = Field(..., description="Whether SUPABASE_URL is set in environment")
#     hf_token_configured: bool = Field(..., description="Whether HF_TOKEN is set in environment")
#     embedding_model: str = Field(..., description="Active embedding model name")
#     generation_model: str = Field(..., description="Active LLM generation model name")
#     total_profiles_loaded: int = Field(..., description="Number of profiles currently in storage")
#     timestamp: str = Field(..., description="UTC timestamp of this health check")


class SystemHealthResponse(BaseModel):
    """Response schema for the /api/health endpoint."""
    status: str = Field(..., description="Overall system status")
    database_connected: bool = Field(
        ..., description="Whether PostgreSQL is reachable"
    )
    database_url_configured: bool = Field(
        ..., description="Whether DATABASE_URL is set in environment"
    )
    hf_token_configured: bool = Field(
        ..., description="Whether HF_TOKEN is set in environment"
    )
    embedding_model: str = Field(..., description="Active embedding model name")
    generation_model: str = Field(..., description="Active LLM generation model name")
    total_profiles_loaded: int = Field(
        ..., description="Number of profiles currently in storage"
    )
    timestamp: str = Field(..., description="UTC timestamp of this health check")
