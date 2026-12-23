
from pydantic import BaseModel, Field


class ConfidenceAssessment(BaseModel):
    """Proposal confidence assessment response."""

    confidence_level: str
    confidence_score: float
    decision: str
    suitability_score: float
    reasons: list[str] = Field(default_factory=list)
    concerns: list[str] = Field(default_factory=list)
    suggested_modifications: list[str] = Field(default_factory=list)
