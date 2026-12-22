
"""
Job Suitability Evaluation Service.

Backward-compatible facade for the modular evaluation package.

Responsibilities:
1. Evaluate skills, experience, portfolio, budget, and timeline.
2. Calculate a unified suitability score.
3. Generate an application recommendation.
4. Assess proposal confidence and submission readiness.

Detailed evaluation logic lives in app.services.evaluation.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

from app.services.evaluation.helpers import (
    extract_profile_data,
    get_value,
    safe_float,
    to_list,
)
from app.services.evaluation.requirements import (
    extract_tech_skills,
    split_job_requirements,
)
from app.services.evaluation.skills import evaluate_skills
from app.services.evaluation.experience import evaluate_experience
from app.services.evaluation.portfolio import evaluate_portfolio
from app.services.evaluation.budget_timeline import (
    evaluate_budget,
    evaluate_timeline,
)
from app.services.evaluation.scoring import calculate_weighted_score
from app.services.evaluation.confidence import (
    assess_proposal_confidence as assess_evidence_confidence,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DEFAULT_WEIGHTS = {
    "skills_match": 0.35,
    "portfolio_match": 0.30,
    "experience_match": 0.15,
    "budget_compatibility": 0.10,
    "timeline_compatibility": 0.10,
}

BAND_APPLY = 80
BAND_REVIEW = 60

UNREALISTIC_DEADLINE_THRESHOLD = 35.0

from app.services.evaluation.service import (
    evaluate_freelancer,
    evaluate_job_suitability,
    assess_proposal_confidence,
)

__all__ = [
    "evaluate_freelancer",
    "evaluate_job_suitability",
    "assess_proposal_confidence",
]
# ---------------------------------------------------------------------------
# Generic Helpers
# ---------------------------------------------------------------------------

def _text(value: Any) -> str:
    """Convert a value into stripped text."""
    if value is None:
        return ""

    return str(value).strip()


def _get(data: Any, key: str, default: Any = None) -> Any:
    """Read data from dictionaries, Pydantic models, or ORM objects."""
    return get_value(data, key, default)


def _safe_score(value: Any) -> float | None:
    """Convert an optional score into a number."""
    score = safe_float(value)

    if score is None:
        return None

    return max(0.0, min(100.0, score))


def _clean_project(project: Any) -> dict[str, Any]:
    """Convert a dictionary or ORM project into a serializable dictionary."""

    if project is None:
        return {}

    if isinstance(project, Mapping):
        return dict(project)

    return {
        "id": str(_get(project, "id", "")),
        "title": _text(_get(project, "title", "")),
        "role": _text(_get(project, "role", "")),
        "project_description": _text(
            _get(project, "project_description", "")
        ),
        "live_url": _get(project, "live_url"),
        "skills": to_list(_get(project, "skills")),
        "score": safe_float(_get(project, "score")),
    }



def _build_requirement_matches(experience_result: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Build requirement-level match results from experience evaluation."""

    matched_requirements = experience_result.get(
        "matched_requirements", []
    ) or []

    unmatched_requirements = experience_result.get(
        "unmatched_requirements", []
    ) or []

    results = []

    for requirement in matched_requirements:
        results.append({
            "requirement": requirement,
            "classification": "Strength",
        })

    for requirement in unmatched_requirements:
        results.append({
            "requirement": requirement,
            "classification": "Gap",
        })

    return results



# # ---------------------------------------------------------------------------
# # Unified Freelancer Evaluation
# # ---------------------------------------------------------------------------

# def evaluate_freelancer(
#     job_title: str,
#     job_description: str,
#     freelancer: Any,
#     portfolio_projects: list[Any] | None = None,
#     required_skills: list[str] | None = None,
#     budget_or_rate: str | None = None,
#     deadline: str | None = None,
#     debug: bool = False,
# ) -> dict[str, Any]:
#     """
#     Evaluate a freelancer against an Upwork job.

#     Returns:
#         final_score
#         total_score
#         recommendation
#         criterion_scores
#         weights
#         matched_skills
#         missing_skills
#         best_project
#         top_portfolio_projects
#         budget
#         timeline
#         explanation
#     """

#     job_title = _text(job_title)
#     job_description = _text(job_description)

#     job_full = f"{job_title}. {job_description}".strip()

#     if not job_full:
#         raise ValueError(
#             "Either job_title or job_description must be provided."
#         )

#     # ------------------------------------------------------------------
#     # 1. Extract freelancer information
#     # ------------------------------------------------------------------

#     profile_data = extract_profile_data(freelancer)

#     profile_skills = to_list(
#         profile_data.get("skills")
#     )

#     if not profile_skills:
#         profile_skills = to_list(
#             _get(freelancer, "skills")
#         )

#     projects = (
#         to_list(portfolio_projects)
#         if portfolio_projects is not None
#         else to_list(profile_data.get("projects"))
#     )

#     if not projects:
#         projects = to_list(
#             _get(freelancer, "projects")
#         )

#     hourly_rate = safe_float(
#         profile_data.get("hourly_rate")
#     )

#     if hourly_rate is None:
#         hourly_rate = 0.0

#     freelancer_name = _text(
#         profile_data.get("name")
#     ) or "Unknown"

#     # ------------------------------------------------------------------
#     # 2. Extract job requirements
#     # ------------------------------------------------------------------

#     requirements = split_job_requirements(
#         job_description
#     )

#     if not requirements:
#         requirements = split_job_requirements(job_title)

#     if not requirements:
#         requirements = [job_full]

#     resolved_required_skills = [
#         _text(skill)
#         for skill in to_list(required_skills)
#         if _text(skill)
#     ]

#     if not resolved_required_skills:
#         resolved_required_skills = extract_tech_skills(
#             job_full
#         )

#     # ------------------------------------------------------------------
#     # 3. Skills evaluation
#     # ------------------------------------------------------------------

#     skills_result = evaluate_skills(
#         freelancer_skills=profile_skills,
#         required_skills=resolved_required_skills,
#         job_description=job_full,
#     )

#     skills_score = _safe_score(
#         skills_result.get("score")
#     )

#     # ------------------------------------------------------------------
#     # 4. Experience evaluation
#     # ------------------------------------------------------------------

#     experience_result = evaluate_experience(
#         job_description=job_full,
#         freelancer=freelancer,
#         requirements=requirements,
#     )

#     experience_score = _safe_score(
#         experience_result.get("score")
#     )

#     # ------------------------------------------------------------------
#     # 5. Portfolio evaluation
#     # ------------------------------------------------------------------

#     portfolio_result = evaluate_portfolio(
#         projects=projects,
#         job_description=job_full,
#         required_skills=resolved_required_skills,
#         requirements=requirements,
#         top_k=5,
#     )

#     portfolio_score = _safe_score(
#         portfolio_result.get("score")
#     )

#     best_project = _clean_project(
#         portfolio_result.get("best_project")
#     )

#     matched_projects = [
#         _clean_project(project)
#         for project in portfolio_result.get(
#             "matched_projects", []
#         )
#     ]

#     # ------------------------------------------------------------------
#     # 6. Budget evaluation
#     # ------------------------------------------------------------------

#     budget_result = evaluate_budget(
#         hourly_rate=hourly_rate,
#         budget_str=budget_or_rate,
#     )

#     budget_score = _safe_score(
#         budget_result.get("score")
#     )

#     # ------------------------------------------------------------------
#     # 7. Timeline evaluation
#     # ------------------------------------------------------------------

#     timeline_result = evaluate_timeline(
#         deadline=deadline,
#         job_description=job_description,
#     )

#     timeline_score = _safe_score(
#         timeline_result.get("score")
#     )

#     # ------------------------------------------------------------------
#     # 8. Dynamic weighted scoring
#     # ------------------------------------------------------------------

#     criterion_scores = {
#         "skills_match": skills_score,
#         "portfolio_match": portfolio_score,
#         "experience_match": experience_score,
#         "budget_compatibility": budget_score,
#         "timeline_compatibility": timeline_score,
#     }

#     scoring_result = calculate_weighted_score(
#         criterion_scores=criterion_scores,
#         weights=DEFAULT_WEIGHTS,
#     )

#     final_score = _safe_score(
#         scoring_result.get("final_score")
#     )

#     if final_score is None:
#         final_score = 0.0

#     normalized_weights = scoring_result.get(
#         "weights", {}
#     )

#     # ------------------------------------------------------------------
#     # 9. Initial recommendation
#     # ------------------------------------------------------------------

#     if final_score >= BAND_APPLY:
#         recommendation = "Apply"

#     elif final_score >= BAND_REVIEW:
#         recommendation = "Review"

#     else:
#         recommendation = "Skip"

#     override_reasons = []

#     # ------------------------------------------------------------------
#     # 10. Recommendation overrides
#     # ------------------------------------------------------------------

#     mandatory_match_pct = safe_float(
#         skills_result.get("mandatory_match_pct")
#     )

#     if (
#         mandatory_match_pct is not None
#         and mandatory_match_pct < 40
#         and recommendation != "Skip"
#     ):
#         recommendation = "Skip"

#         override_reasons.append(
#             "Critical mandatory technical skills are missing."
#         )

#     budget_over_pct = safe_float(
#         budget_result.get("over_budget_pct")
#     )

#     if (
#         budget_result.get("compatible") is False
#         and budget_over_pct is not None
#         and budget_over_pct > 30
#         and recommendation == "Apply"
#     ):
#         recommendation = "Review"

#         override_reasons.append(
#             "Freelancer rate exceeds the client budget by over 30%."
#         )

#     if (
#         timeline_score is not None
#         and timeline_score <= UNREALISTIC_DEADLINE_THRESHOLD
#         and timeline_result.get("compatible") is False
#         and recommendation != "Skip"
#     ):
#         recommendation = "Skip"

#         override_reasons.append(
#             "The project deadline may be unrealistic."
#         )

#     # ------------------------------------------------------------------
#     # 11. Requirement classifications
#     # ------------------------------------------------------------------

#     requirement_matches = _build_requirement_matches(
#         experience_result
#     )

#     experience_strengths = experience_result.get(
#         "matched_requirements", []
#     )

#     experience_gaps = experience_result.get(
#         "unmatched_requirements", []
#     )

#     # ------------------------------------------------------------------
#     # 12. Explanation
#     # ------------------------------------------------------------------

#     explanation_parts = [
#         f"Overall suitability score: {final_score:.1f}/100.",
#         f"Recommendation: {recommendation}.",
#     ]

#     explanation_parts.append(
#         f"Skills score: {skills_score if skills_score is not None else 'Unavailable'}."
#     )

#     explanation_parts.append(
#         f"Portfolio score: {portfolio_score if portfolio_score is not None else 'Unavailable'}."
#     )

#     explanation_parts.append(
#         f"Experience score: {experience_score if experience_score is not None else 'Unavailable'}."
#     )

#     if budget_score is not None:
#         explanation_parts.append(
#             f"Budget score: {budget_score}."
#         )

#     if timeline_score is not None:
#         explanation_parts.append(
#             f"Timeline score: {timeline_score}."
#         )

#     if scoring_result.get("unavailable_criteria"):
#         explanation_parts.append(
#             "Unavailable criteria were excluded from weighted scoring."
#         )

#     explanation_parts.extend(override_reasons)

#     explanation = " ".join(explanation_parts)

#     # ------------------------------------------------------------------
#     # 13. Debug output
#     # ------------------------------------------------------------------

#     debug_output = "\n".join([
#         f"=== EVALUATION FOR: {freelancer_name} ===",
#         f"Final score: {final_score}",
#         f"Recommendation: {recommendation}",
#         f"Criterion scores: {criterion_scores}",
#         f"Normalized weights: {normalized_weights}",
#         f"Unavailable criteria: {scoring_result.get('unavailable_criteria', [])}",
#         f"Matched skills: {skills_result.get('matched_skills', [])}",
#         f"Missing skills: {skills_result.get('missing_skills', [])}",
#         f"Best project: {best_project.get('title', 'None')}",
#         f"Override reasons: {override_reasons}",
#     ])

#     if debug:
#         logger.debug("%s", debug_output)

#     # ------------------------------------------------------------------
#     # 14. Return evaluation
#     # ------------------------------------------------------------------

#     return {
#         "final_score": float(final_score),
#         "total_score": float(final_score),
#         "recommendation": recommendation,
#         "explanation": explanation,
#         "override_reasons": override_reasons,

#         "criterion_scores": criterion_scores,
#         "weights": normalized_weights,

#         "available_criteria": scoring_result.get(
#             "available_criteria", []
#         ),
#         "unavailable_criteria": scoring_result.get(
#             "unavailable_criteria", []
#         ),

#         "matched_skills": skills_result.get(
#             "matched_skills", []
#         ),
#         "missing_skills": skills_result.get(
#             "missing_skills", []
#         ),
#         "required_skills": skills_result.get(
#             "required_skills", []
#         ),
#         "skills": skills_result,

#         "experience": experience_result,
#         "experience_strengths": experience_strengths,
#         "experience_partial": [],
#         "experience_gaps": experience_gaps,

#         "portfolio": portfolio_result,
#         "top_portfolio_projects": matched_projects[:3],
#         "best_project": best_project or None,

#         "requirement_matches": requirement_matches,

#         "budget": budget_result,
#         "timeline": timeline_result,

#         "has_deadline": (
#             timeline_result.get("has_deadline", False)
#         ),

#         "profile_skills": profile_skills,
#         "debug_output": debug_output,
#     }


# # ---------------------------------------------------------------------------
# # Backward Compatibility
# # ---------------------------------------------------------------------------

# def evaluate_job_suitability(
#     profile: Any,
#     portfolio_matches: list[Any],
#     job_title: str,
#     job_description: str,
#     required_skills: list[str],
#     optional_skills: list[str] | None = None,
#     budget_str: str | None = None,
#     deadline_str: str | None = None,
# ) -> dict[str, Any]:
#     """
#     Backward-compatible wrapper around evaluate_freelancer.

#     optional_skills is retained for existing callers.
#     Optional skills are not treated as mandatory requirements.
#     """
#     return evaluate_freelancer(
#         job_title=job_title,
#         job_description=job_description,
#         freelancer=profile,
#         portfolio_projects=portfolio_matches,
#         required_skills=required_skills,
#         budget_or_rate=budget_str,
#         deadline=deadline_str,
#     )


# # ---------------------------------------------------------------------------
# # Proposal Confidence Assessment
# # ---------------------------------------------------------------------------

# def assess_proposal_confidence(
#     evaluation: dict[str, Any] | None = None,
#     proposal_text: str = "",
#     profile: Any = None,
#     job_input: dict[str, Any] | None = None,
#     portfolio_projects: list[Any] | None = None,
# ) -> dict[str, Any]:
#     """
#     Assess proposal submission readiness.

#     Preserves the legacy function arguments and return fields.
#     Confidence is based on evidence completeness and suitability.
#     """

#     job_input = job_input or {}
#     proposal_text = proposal_text or ""

#     # Generate evaluation when one was not provided.
#     if not evaluation:
#         profile_data = profile or {}

#         evaluation = evaluate_freelancer(
#             job_title=_text(
#                 _get(job_input, "job_title", "")
#             ),
#             job_description=_text(
#                 _get(job_input, "job_description", "")
#             ),
#             freelancer=profile_data,
#             portfolio_projects=(
#                 portfolio_projects
#                 if portfolio_projects is not None
#                 else to_list(
#                     _get(profile_data, "projects")
#                 )
#             ),
#             required_skills=to_list(
#                 _get(job_input, "required_skills", [])
#             ),
#             budget_or_rate=_get(
#                 job_input, "budget_or_rate"
#             ),
#             deadline=_get(
#                 job_input, "deadline"
#             ),
#         )

#     if not isinstance(evaluation, Mapping):
#         raise TypeError("evaluation must be a mapping.")

#     # Evidence completeness confidence.
#     evidence_result = assess_evidence_confidence(
#         evaluation
#     )

#     confidence_score = evidence_result["confidence_score"]

#     criterion_scores = evaluation.get(
#         "criterion_scores", {}
#     )

#     if not isinstance(criterion_scores, Mapping):
#         criterion_scores = {}

#     final_score = safe_float(
#         evaluation.get("final_score")
#     ) or 0.0

#     recommendation = str(
#         evaluation.get("recommendation", "Review")
#     )

#     budget_score = safe_float(
#         criterion_scores.get("budget_compatibility")
#     )

#     timeline_score = safe_float(
#         criterion_scores.get("timeline_compatibility")
#     )

#     has_deadline = bool(
#         evaluation.get("has_deadline", False)
#     )

#     missing_skills = to_list(
#         evaluation.get("missing_skills")
#     )

#     matched_skills = to_list(
#         evaluation.get("matched_skills")
#     )

#     best_project = evaluation.get("best_project") or {}

#     best_project_score = safe_float(
#         best_project.get("score")
#     ) or 0.0

#     requirement_matches = to_list(
#         evaluation.get("requirement_matches")
#     )

#     gap_count = sum(
#         1
#         for match in requirement_matches
#         if (
#             isinstance(match, Mapping)
#             and match.get("classification") == "Gap"
#         )
#     )

#     gap_ratio = (
#         gap_count / len(requirement_matches)
#         if requirement_matches
#         else 0.0
#     )

#     reasons = []
#     concerns = []
#     modifications = []

#     # Positive signals.
#     if matched_skills:
#         reasons.append(
#             "Matched skills: "
#             + ", ".join(matched_skills[:4])
#         )

#     if best_project and best_project_score >= 50:
#         reasons.append(
#             f"Relevant portfolio project: "
#             f"{best_project.get('title', 'Portfolio project')}."
#         )

#     if budget_score is not None and budget_score >= 80:
#         reasons.append("Budget compatibility is strong.")

#     if timeline_score is not None and timeline_score >= 70:
#         reasons.append("Timeline score is acceptable.")

#     # Concerns.
#     if missing_skills:
#         concerns.append(
#             "Missing required skills: "
#             + ", ".join(missing_skills)
#         )

#     if not best_project:
#         concerns.append(
#             "No matching portfolio project was identified."
#         )

#     if budget_score is not None and budget_score < 70:
#         concerns.append(
#             "Budget compatibility needs review."
#         )

#     if (
#         timeline_score is not None
#         and has_deadline
#         and timeline_score < 70
#     ):
#         concerns.append(
#             "The project deadline needs review."
#         )

#     if gap_ratio > 0:
#         concerns.append(
#             f"{gap_count} requirement(s) lack direct experience evidence."
#         )

#     # Proposal text checks.
#     screening_questions = to_list(
#         _get(job_input, "screening_questions")
#     )

#     if screening_questions and len(proposal_text.strip()) < 200:
#         concerns.append(
#             "Check that the proposal answers every screening question."
#         )

#         modifications.append(
#             "Provide clear, direct answers to all client screening questions."
#         )

#     if ".." in proposal_text or "  " in proposal_text:
#         modifications.append(
#             "Review proposal formatting and remove accidental punctuation or spaces."
#         )

#     if missing_skills:
#         modifications.append(
#             "Address missing skills honestly and explain relevant transferable experience."
#         )

#     if gap_ratio > 0:
#         modifications.append(
#             "Explain how you would approach requirements without direct experience evidence."
#         )

#     if budget_score is not None and budget_score < 80:
#         modifications.append(
#             "Consider acknowledging the client's budget or proposing milestones."
#         )

#     # Confidence level.
#     if (
#         final_score < 50
#         or recommendation == "Skip"
#         or gap_ratio > 0.50
#         or (budget_score is not None and budget_score < 40)
#         or (
#             has_deadline
#             and timeline_score is not None
#             and timeline_score < 40
#         )
#     ):
#         confidence_level = "Low"

#     elif (
#         final_score >= 75
#         and best_project_score >= 50
#         and not missing_skills
#         and (budget_score is None or budget_score >= 70)
#         and (
#             not has_deadline
#             or timeline_score is None
#             or timeline_score >= 70
#         )
#     ):
#         confidence_level = "High"

#     else:
#         confidence_level = "Medium"

#     # Submission decision.
#     if confidence_level == "Low" or recommendation == "Skip":
#         decision = "Do Not Send"

#     elif confidence_level == "High" and not concerns:
#         decision = "Send"

#     else:
#         decision = "Send with Modifications"

#     return {
#         "confidence_level": confidence_level,
#         "confidence_score": confidence_score,
#         "decision": decision,
#         "suitability_score": round(final_score, 1),
#         "reasons": reasons,
#         "concerns": concerns,
#         "suggested_modifications": modifications,
#     }
