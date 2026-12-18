
"""
Evaluation confidence assessment.

Confidence measures how complete the evaluation evidence is.
It does not measure whether the freelancer is suitable for the job.
"""

from collections.abc import Mapping
from typing import Any

from app.services.evaluation.helpers import clamp_score, safe_float


EVALUATION_CRITERIA = (
    "skills_match",
    "portfolio_match",
    "experience_match",
    "budget_compatibility",
    "timeline_compatibility",
)


def assess_proposal_confidence(
    evaluation_result: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """
    Assess confidence based on the completeness of evaluation evidence.

    Expected input:
        {
            "criterion_scores": {
                "skills_match": 90,
                "portfolio_match": 80,
                "experience_match": 70,
                "budget_compatibility": None,
                "timeline_compatibility": None,
            }
        }
    """
    if not isinstance(evaluation_result, Mapping):
        return {
            "confidence_score": 0.0,
            "confidence_level": "low",
            "available_criteria": [],
            "unavailable_criteria": list(EVALUATION_CRITERIA),
            "note": "Evaluation evidence is unavailable.",
        }

    criterion_scores = evaluation_result.get("criterion_scores", {})

    if not isinstance(criterion_scores, Mapping):
        criterion_scores = {}

    available_criteria = []
    unavailable_criteria = []

    for criterion in EVALUATION_CRITERIA:
        score = safe_float(criterion_scores.get(criterion))

        if score is None:
            unavailable_criteria.append(criterion)
        else:
            available_criteria.append(criterion)

    coverage = (
        len(available_criteria) / len(EVALUATION_CRITERIA)
    ) * 100

    confidence_score = round(clamp_score(coverage), 2)

    if confidence_score >= 80:
        confidence_level = "high"
    elif confidence_score >= 60:
        confidence_level = "medium"
    else:
        confidence_level = "low"

    return {
        "confidence_score": confidence_score,
        "confidence_level": confidence_level,
        "available_criteria": available_criteria,
        "unavailable_criteria": unavailable_criteria,
        "note": (
            f"Confidence is based on {len(available_criteria)} "
            f"of {len(EVALUATION_CRITERIA)} available evaluation criteria."
        ),
    }
