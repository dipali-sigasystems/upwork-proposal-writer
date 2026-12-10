"""
Job Suitability Evaluation Router.

POST /api/evaluate
  Accepts a job description + freelancer profile ID, runs the unified
  evaluate_freelancer scoring engine, and returns a full scored report.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.services import supabase_service
from app.schemas.evaluation import ConfidenceAssessment
from app.services.evaluation_service import evaluate_freelancer

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/evaluate", tags=["Job Suitability Evaluator"])


# ── Request / Response Schemas ────────────────────────────────────────────────

class EvaluateJobRequest(BaseModel):
    """Payload to evaluate how suitable a job posting is for a specific freelancer."""
    profile_id: str = Field(..., description="UUID of the freelancer profile to evaluate against")
    job_title: str = Field(..., min_length=3, max_length=200, description="Job posting title")
    job_description: str = Field(..., min_length=10, description="Full job posting description")
    required_skills: List[str] = Field(default_factory=list, description="Explicitly listed required skills")
    optional_skills: List[str] = Field(default_factory=list, description="Nice-to-have or optional skills")
    budget_or_rate: Optional[str] = Field(default=None, description="Client budget or hourly rate string")
    deadline: Optional[str] = Field(default=None, description="Project deadline or duration hint")
    portfolio_match_count: int = Field(default=5, ge=1, le=10, description="Number of portfolio projects to retrieve")


class CriterionScore(BaseModel):
    name: str
    score: float
    weight: float
    weighted_contribution: float
    included: bool = True
    note: Optional[str] = None


class RequirementMatch(BaseModel):
    requirement: str
    similarity: float
    matched_sentence: Optional[str] = None
    classification: str  # "Strength" | "Partial" | "Gap"
    source: Optional[str] = None


class PerReqBestProject(BaseModel):
    requirement: str
    best_project_title: str
    similarity: float
    matched_clause: Optional[str] = None


class EvaluateJobResponse(BaseModel):
    """Full suitability evaluation report."""
    profile_id: str
    profile_name: str
    job_title: str

    final_score: float
    recommendation: str          # "Apply" | "Review" | "Skip"
    explanation: str
    override_reasons: List[str]

    criterion_scores: Dict[str, float]
    criterion_details: List[CriterionScore]
    has_deadline: bool

    matched_skills: List[str]
    missing_skills: List[str]
    required_skills: List[str]
    optional_skills: List[str]

    top_portfolio_projects: List[Dict[str, Any]]
    best_project: Optional[Dict[str, Any]] = None
    per_requirement_best_project: List[PerReqBestProject] = Field(default_factory=list)

    experience_strengths: List[str]
    experience_partial: List[str] = Field(default_factory=list)
    experience_gaps: List[str]
    requirement_matches: List[RequirementMatch] = Field(default_factory=list)

    budget: Dict[str, Any]
    timeline: Dict[str, Any]

    profile_skills: List[str]
    confidence_assessment: Optional[ConfidenceAssessment] = None
    debug_output: Optional[str] = None


# ── Endpoint ──────────────────────────────────────────────────────────────────

@router.post(
    "",
    response_model=EvaluateJobResponse,
    summary="Evaluate job suitability for a freelancer",
    description=(
        "Uses the single unified evaluate_freelancer engine. "
        "Guarantees that card scores and Suitability Report scores are identical."
    ),
)
def evaluate_job(req: EvaluateJobRequest) -> EvaluateJobResponse:
    # ── 1. Fetch profile ──────────────────────────────────────────────────────
    profile = supabase_service.get_profile_by_id(req.profile_id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile '{req.profile_id}' not found.",
        )
    profile_dict = profile.dict() if hasattr(profile, "dict") else dict(profile)

    # ── 2. Retrieve portfolio projects for this profile ──────────────────────
    try:
        portfolio_projects = supabase_service.list_portfolio_projects(profile_id=req.profile_id)
    except Exception as err:
        logger.warning(f"Portfolio retrieval failed: {err}. Proceeding with empty portfolio.")
        portfolio_projects = []

    # ── 3. Run the UNIFIED evaluation engine ──────────────────────────────────
    result = evaluate_freelancer(
        job_title=req.job_title,
        job_description=req.job_description,
        freelancer=profile_dict,
        portfolio_projects=portfolio_projects,
        required_skills=req.required_skills,
        budget_or_rate=req.budget_or_rate,
        deadline=req.deadline,
        debug=False,
    )

    has_deadline = result["has_deadline"]
    weights = result["weights"]
    c_scores = result["criterion_scores"]

    criterion_details = [
        CriterionScore(
            name="Skills Match",
            score=c_scores["skills_match"],
            weight=weights["skills_match"],
            weighted_contribution=round(c_scores["skills_match"] * weights["skills_match"], 2),
            included=True,
        ),
        CriterionScore(
            name="Portfolio Match",
            score=c_scores["portfolio_match"],
            weight=weights["portfolio_match"],
            weighted_contribution=round(c_scores["portfolio_match"] * weights["portfolio_match"], 2),
            included=True,
        ),
        CriterionScore(
            name="Experience Match",
            score=c_scores["experience_match"],
            weight=weights["experience_match"],
            weighted_contribution=round(c_scores["experience_match"] * weights["experience_match"], 2),
            included=True,
        ),
        CriterionScore(
            name="Budget Compatibility",
            score=c_scores["budget_compatibility"],
            weight=weights["budget_compatibility"],
            weighted_contribution=round(c_scores["budget_compatibility"] * weights["budget_compatibility"], 2),
            included=True,
        ),
        CriterionScore(
            name="Timeline Compatibility",
            score=c_scores["timeline_compatibility"],
            weight=weights.get("timeline_compatibility", 0.0),
            weighted_contribution=round(c_scores["timeline_compatibility"] * weights.get("timeline_compatibility", 0.0), 2),
            included=has_deadline,
            note="No deadline provided; 10% weight redistributed to other criteria" if not has_deadline else None,
        ),
    ]

    req_matches = [
        RequirementMatch(
            requirement=m["requirement"],
            similarity=m["similarity"],
            matched_sentence=m.get("matched_sentence"),
            classification=m["classification"],
            source=m.get("source"),
        )
        for m in result.get("requirement_matches", [])
    ]

    per_req_best_proj = [
        PerReqBestProject(
            requirement=p["requirement"],
            best_project_title=p["best_project_title"],
            similarity=p["similarity"],
            matched_clause=p.get("matched_clause"),
        )
        for p in result.get("per_requirement_best_project", [])
    ]

    return EvaluateJobResponse(
        profile_id=req.profile_id,
        profile_name=profile_dict.get("name", ""),
        job_title=req.job_title,
        final_score=result["final_score"],
        recommendation=result["recommendation"],
        explanation=result["explanation"],
        override_reasons=result["override_reasons"],
        criterion_scores=c_scores,
        criterion_details=criterion_details,
        has_deadline=has_deadline,
        matched_skills=result["matched_skills"],
        missing_skills=result["missing_skills"],
        required_skills=result["required_skills"],
        optional_skills=result.get("optional_skills", []),
        top_portfolio_projects=result["top_portfolio_projects"],
        best_project=result.get("best_project"),
        per_requirement_best_project=per_req_best_proj,
        experience_strengths=result["experience_strengths"],
        experience_partial=result.get("experience_partial", []),
        experience_gaps=result["experience_gaps"],
        requirement_matches=req_matches,
        budget=result["budget"],
        timeline=result["timeline"],
        profile_skills=result["profile_skills"],
        debug_output=result.get("debug_output"),
    )
