
"""
Evaluation API schemas.

Defines request and response models for job suitability evaluation.
"""

from typing import Any

from pydantic import BaseModel, Field

from app.schemas.confidence import ConfidenceAssessment


# ============================================================
# Request schemas
# ============================================================

class EvaluateJobRequest(BaseModel):
    """Request payload for evaluating a job against a freelancer profile."""

    profile_id: str
    job_title: str
    job_description: str

    required_skills: list[str] = Field(default_factory=list)
    optional_skills: list[str] = Field(default_factory=list)

    budget_or_rate: str | None = None
    deadline: str | None = None

    portfolio_match_count: int = Field(default=5, ge=1, le=50)


# ============================================================
# Evaluation criterion schemas
# ============================================================

class CriterionScore(BaseModel):
    """Score and weighted contribution for one evaluation criterion."""

    name: str
    score: float | None = None
    weight: float = 0.0
    weighted_contribution: float = 0.0
    included: bool = True
    note: str | None = None


# ============================================================
# Requirement matching schemas
# ============================================================

class RequirementMatch(BaseModel):
    """Describes how a freelancer satisfies a job requirement."""

    requirement: str
    similarity: float | None = None
    matched_sentence: str | None = None
    classification: str
    source: str | None = None


class PerReqBestProject(BaseModel):
    """Best portfolio project identified for a requirement."""

    requirement: str
    best_project_title: str
    similarity: float
    matched_clause: str | None = None


# ============================================================
# Evaluation response schema
# ============================================================

class EvaluateJobResponse(BaseModel):
    """Complete job suitability evaluation response."""

    profile_id: str
    profile_name: str | None = None
    job_title: str

    # Overall evaluation
    final_score: float
    recommendation: str
    explanation: str
    override_reasons: list[str] = Field(default_factory=list)

    # Criterion scores
    criterion_scores: dict[str, float | None] = Field(default_factory=dict)
    criterion_details: list[CriterionScore] = Field(default_factory=list)

    # Deadline
    has_deadline: bool = False

    # Skills
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    required_skills: list[str] = Field(default_factory=list)
    optional_skills: list[str] = Field(default_factory=list)
    profile_skills: list[str] = Field(default_factory=list)

    # Portfolio
    top_portfolio_projects: list[dict[str, Any]] = Field(default_factory=list)
    best_project: dict[str, Any] | None = None
    per_requirement_best_project: list[PerReqBestProject] = Field(
        default_factory=list
    )

    # Experience
    experience_strengths: list[Any] = Field(default_factory=list)
    experience_partial: list[Any] = Field(default_factory=list)
    experience_gaps: list[Any] = Field(default_factory=list)
    requirement_matches: list[RequirementMatch] = Field(default_factory=list)

    # Budget and timeline
    budget: dict[str, Any] = Field(default_factory=dict)
    timeline: dict[str, Any] = Field(default_factory=dict)

    # Confidence assessment
    confidence_assessment: ConfidenceAssessment | None = None

    # Debug information
    debug_output: dict[str, Any] | None = None
