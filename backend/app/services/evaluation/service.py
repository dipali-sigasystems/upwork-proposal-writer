
from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

from app.services.evaluation.budget_timeline import (
    evaluate_budget,
    evaluate_timeline,
)
from app.services.evaluation.confidence import (
    assess_proposal_confidence as assess_evidence_confidence,
)
from app.services.evaluation.experience import evaluate_experience
from app.services.evaluation.helpers import (
    extract_profile_data,
    get_value,
    safe_float,
    to_list,
)
from app.services.evaluation.portfolio import evaluate_portfolio
from app.services.evaluation.requirements import (
    extract_tech_skills,
    split_job_requirements,
)
from app.services.evaluation.scoring import (
    DEFAULT_WEIGHTS,
    calculate_weighted_score,
)
from app.services.evaluation.skills import evaluate_skills


logger = logging.getLogger(__name__)

BAND_APPLY = 80
BAND_REVIEW = 60
UNREALISTIC_DEADLINE_THRESHOLD = 35.0


# ---------------------------------------------------------
# Helper functions
# ---------------------------------------------------------

def _text(value: Any) -> str:
    return str(value).strip() if value is not None else ""


def _get(
    data: Any,
    key: str,
    default: Any = None,
) -> Any:
    return get_value(data, key, default)


def _safe_score(value: Any) -> float | None:
    score = safe_float(value)

    if score is None:
        return None

    return max(0.0, min(100.0, score))


def _clean_project(project: Any) -> dict[str, Any]:
    if project is None:
        return {}

    if isinstance(project, Mapping):
        return dict(project)

    skills = []

    for skill in to_list(_get(project, "skills")):
        if isinstance(skill, str):
            skills.append(skill)
        else:
            name = _get(skill, "name")
            if name:
                skills.append(_text(name))

    return {
        "id": str(_get(project, "id", "")),
        "title": _text(_get(project, "title", "")),
        "role": _text(_get(project, "role", "")),
        "project_description": _text(
            _get(project, "project_description", "")
        ),
        "live_url": _get(project, "live_url"),
        "skills": skills,
        "score": safe_float(_get(project, "score")),
    }


def _build_requirement_matches(
    experience_result: dict[str, Any],
) -> list[dict[str, Any]]:
    matched = experience_result.get(
        "matched_requirements", []
    ) or []

    unmatched = experience_result.get(
        "unmatched_requirements", []
    ) or []

    results = []

    for requirement in matched:
        item = (
            dict(requirement)
            if isinstance(requirement, Mapping)
            else {"requirement": requirement}
        )
        item["classification"] = "Strength"
        results.append(item)

    for requirement in unmatched:
        item = (
            dict(requirement)
            if isinstance(requirement, Mapping)
            else {"requirement": requirement}
        )
        item["classification"] = "Gap"
        results.append(item)

    return results


def _build_hourly_budget(job: Any) -> str | None:
    """
    Build a budget string only from explicitly hourly fields.

    General budget_min and budget_max are deliberately excluded
    because they may represent fixed-price project budgets.
    """
    minimum = safe_float(_get(job, "hourly_rate_min"))
    maximum = safe_float(_get(job, "hourly_rate_max"))

    if minimum is not None and maximum is not None:
        if minimum > maximum:
            logger.warning(
                "Job hourly budget minimum exceeds maximum."
            )
            return None

        return f"{minimum}-{maximum} per hour"

    if minimum is not None:
        return f"{minimum} per hour"

    if maximum is not None:
        return f"{maximum} per hour"

    return None


# ---------------------------------------------------------
# Main freelancer evaluation
# ---------------------------------------------------------

def evaluate_freelancer(
    profile: Any,
    job: Any,
    projects: list[Any] | None = None,
    weights: dict[str, float] | None = None,
) -> dict[str, Any]:
    """
    Evaluate freelancer suitability for an Upwork job.

    Evaluates:
    - Skills
    - Portfolio
    - Experience
    - Hourly budget compatibility
    - Project timeline

    Returns component scores and an overall suitability score.
    """

    try:
        profile_data = extract_profile_data(profile)

        job_description = _text(
            _get(job, "description")
            or _get(job, "job_description")
        )

        job_title = _text(_get(job, "title"))

        # -------------------------------------------------
        # Extract requirements
        # -------------------------------------------------

        job_requirements = split_job_requirements(
            job_description
        )

        required_skills = extract_tech_skills(
            job_description
        )

        if not required_skills:
            required_skills = to_list(
                _get(job, "required_skills")
            )

        project_data = (
            projects
            if projects is not None
            else profile_data.get("projects", [])
        )

        # -------------------------------------------------
        # Skills evaluation
        # -------------------------------------------------

        skills_result = evaluate_skills(
            freelancer_skills=profile_data.get(
                "skills", []
            ),
            required_skills=required_skills,
            job_description=job_description,
        )

        # -------------------------------------------------
        # Portfolio evaluation
        # -------------------------------------------------

        portfolio_result = evaluate_portfolio(
            projects=project_data,
            job_description=job_description,
            required_skills=required_skills,
            requirements=job_requirements,
            top_k=5,
        )

        # -------------------------------------------------
        # Experience evaluation
        # -------------------------------------------------

        experience_result = evaluate_experience(
            job_description=job_description,
            freelancer=profile_data,
            requirements=job_requirements,
        )

        # -------------------------------------------------
        # Budget evaluation
        # -------------------------------------------------

        budget_str = _build_hourly_budget(job)

        budget_result = evaluate_budget(
            hourly_rate=profile_data.get("hourly_rate"),
            budget_str=budget_str,
        )

        # -------------------------------------------------
        # Timeline evaluation
        # -------------------------------------------------

        project_duration = _get(
            job,
            "project_duration",
        )

        timeline_result = evaluate_timeline(
            deadline=project_duration,
            job_description=job_description,
        )

        # -------------------------------------------------
        # Component scores
        # -------------------------------------------------

        component_scores = {
            "skills_match": _safe_score(
                skills_result.get("score")
            ),
            "portfolio_match": _safe_score(
                portfolio_result.get("score")
            ),
            "experience_match": _safe_score(
                experience_result.get("score")
            ),
            "budget_compatibility": _safe_score(
                budget_result.get("score")
            ),
            "timeline_compatibility": _safe_score(
                timeline_result.get("score")
            ),
        }

        # -------------------------------------------------
        # Weighted suitability score
        # -------------------------------------------------

        active_weights = (
            weights.copy()
            if weights is not None
            else DEFAULT_WEIGHTS.copy()
        )

        scoring_result = calculate_weighted_score(
            criterion_scores=component_scores,
            weights=active_weights,
        )

        suitability_score = _safe_score(
            scoring_result.get("final_score")
        )

        # -------------------------------------------------
        # Recommendation
        # -------------------------------------------------

        if suitability_score is None:
            recommendation = "REVIEW"

        elif suitability_score >= BAND_APPLY:
            recommendation = "APPLY"

        elif suitability_score >= BAND_REVIEW:
            recommendation = "REVIEW"

        else:
            recommendation = "SKIP"

        timeline_score = component_scores[
            "timeline_compatibility"
        ]

        timeline_compatible = timeline_result.get(
            "compatible"
        )

        if (
            timeline_compatible is False
            and timeline_score is not None
            and timeline_score
            <= UNREALISTIC_DEADLINE_THRESHOLD
        ):
            recommendation = "SKIP"

        # -------------------------------------------------
        # Best portfolio project
        # -------------------------------------------------

        best_project = portfolio_result.get(
            "best_project"
        )

        cleaned_best_project = _clean_project(
            best_project
        )

        # -------------------------------------------------
        # Requirement matches
        # -------------------------------------------------

        requirement_matches = _build_requirement_matches(
            experience_result
        )

        matched_requirements = experience_result.get(
            "matched_requirements", []
        ) or []

        unmatched_requirements = experience_result.get(
            "unmatched_requirements", []
        ) or []

        # -------------------------------------------------
        # Final response
        # -------------------------------------------------

        return {
            "job_id": str(_get(job, "id", "")),
            "job_title": job_title,

            "suitability_score": suitability_score,
            "recommendation": recommendation,

            "component_scores": component_scores,
            "weights": scoring_result.get(
                "weights", {}
            ),
            "scoring_details": scoring_result,

            "skills_evaluation": skills_result,
            "portfolio_evaluation": portfolio_result,
            "experience_evaluation": experience_result,
            "budget_evaluation": budget_result,
            "timeline_evaluation": timeline_result,

            "best_project": cleaned_best_project,
            "requirement_matches": requirement_matches,

            "matched_requirements": matched_requirements,
            "unmatched_requirements": unmatched_requirements,

            "job_requirements": job_requirements,
            "required_skills": required_skills,
        }

    except Exception:
        logger.exception(
            "Freelancer evaluation failed"
        )
        raise


# ---------------------------------------------------------
# Backward-compatible wrapper
# ---------------------------------------------------------

def evaluate_job_suitability(
    profile: Any,
    job: Any,
    projects: list[Any] | None = None,
    weights: dict[str, float] | None = None,
) -> dict[str, Any]:

    return evaluate_freelancer(
        profile=profile,
        job=job,
        projects=projects,
        weights=weights,
    )


# ---------------------------------------------------------
# Proposal confidence
# ---------------------------------------------------------

def assess_proposal_confidence(
    evaluation: dict[str, Any],
    proposal_text: str = "",
) -> dict[str, Any]:

    if not isinstance(evaluation, Mapping):
        raise TypeError(
            "evaluation must be a dictionary-like object"
        )

    suitability_score = _safe_score(
        evaluation.get("suitability_score")
    )

    evidence = {
        "suitability_score": suitability_score,

        "skills_score": _safe_score(
            (evaluation.get("skills_evaluation") or {}).get(
                "score"
            )
        ),

        "portfolio_score": _safe_score(
            (evaluation.get("portfolio_evaluation") or {}).get(
                "score"
            )
        ),

        "experience_score": _safe_score(
            (evaluation.get("experience_evaluation") or {}).get(
                "score"
            )
        ),

        "budget_score": _safe_score(
            (evaluation.get("budget_evaluation") or {}).get(
                "score"
            )
        ),

        "timeline_score": _safe_score(
            (evaluation.get("timeline_evaluation") or {}).get(
                "score"
            )
        ),

        "has_portfolio_evidence": bool(
            evaluation.get("best_project")
        ),

        "proposal_length": len(
            _text(proposal_text)
        ),
    }

    scoring_details = (
        evaluation.get("scoring_details") or {}
    )

    evidence_confidence = assess_evidence_confidence(
        scoring_details
    )

    return {
        "suitability_score": suitability_score,
        "recommendation": evaluation.get(
            "recommendation", "REVIEW"
        ),
        "evidence": evidence,
        "evidence_confidence": evidence_confidence,
    }
