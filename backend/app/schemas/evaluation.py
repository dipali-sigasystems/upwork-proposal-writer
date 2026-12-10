from enum import Enum
from typing import List, Optional, Dict, Literal

from pydantic import BaseModel, Field, field_validator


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

