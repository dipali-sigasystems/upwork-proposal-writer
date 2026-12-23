
"""
Weighted scoring engine for job suitability evaluation.

Responsibilities:
- Calculate weighted evaluation scores.
- Dynamically normalize weights for available criteria.
- Exclude unavailable criteria from scoring.
- Return an explainable scoring breakdown.
"""

from typing import Any, Mapping

from app.services.evaluation.helpers import (
    clamp_score,
    safe_float,
)


# Default criterion weights.
# Total weight = 100%.
DEFAULT_WEIGHTS = {
    "skills_match": 0.35,
    "portfolio_match": 0.25,
    "experience_match": 0.20,
    "budget_compatibility": 0.10,
    "timeline_compatibility": 0.10,
}


def calculate_weighted_score(
    criterion_scores: Mapping[str, Any],
    weights: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    """
    Calculate the final weighted suitability score.

    Unavailable criteria (None) are excluded, and remaining
    weights are normalized automatically.

    Args:
        criterion_scores:
            Dictionary containing criterion scores.

        weights:
            Optional custom criterion weights.

    Returns:
        Dictionary containing:
        - final_score
        - weights
        - available_criteria
        - unavailable_criteria
        - criterion_scores
        - note
    """

    if not isinstance(criterion_scores, Mapping):
        raise TypeError(
            "criterion_scores must be a mapping."
        )

    configured_weights = dict(
        weights or DEFAULT_WEIGHTS
    )

    if not configured_weights:
        raise ValueError(
            "At least one criterion weight is required."
        )

    # Validate weights.
    validated_weights = {}

    for criterion, weight in configured_weights.items():
        numeric_weight = safe_float(weight)

        if numeric_weight is None or numeric_weight < 0:
            raise ValueError(
                f"Invalid weight for {criterion}: {weight}"
            )

        validated_weights[criterion] = numeric_weight

    if sum(validated_weights.values()) <= 0:
        raise ValueError(
            "The total criterion weight must be greater than zero."
        )

    available_scores = {}
    unavailable_criteria = []

    for criterion, weight in validated_weights.items():
        score = safe_float(
            criterion_scores.get(criterion)
        )

        if weight == 0:
            unavailable_criteria.append(criterion)
            continue

        if score is None:
            unavailable_criteria.append(criterion)
            continue

        available_scores[criterion] = clamp_score(score)

    if not available_scores:
        return {
            "final_score": None,
            "weights": {},
            "available_criteria": [],
            "unavailable_criteria": unavailable_criteria,
            "criterion_scores": {},
            "note": "No evaluation criteria are available.",
        }

    available_weight_total = sum(
        validated_weights[criterion]
        for criterion in available_scores
    )

    # Normalize the weights of available criteria.
    normalized_weights = {
        criterion: round(
            validated_weights[criterion]
            / available_weight_total,
            6,
        )
        for criterion in available_scores
    }

    # Calculate weighted score.
    final_score = sum(
        available_scores[criterion]
        * normalized_weights[criterion]
        for criterion in available_scores
    )

    return {
        "final_score": round(
            clamp_score(final_score),
            2,
        ),
        "weights": normalized_weights,
        "available_criteria": list(
            available_scores.keys()
        ),
        "unavailable_criteria": unavailable_criteria,
        "criterion_scores": available_scores,
        "note": (
            f"Calculated final score using "
            f"{len(available_scores)} available criteria. "
            f"Unavailable criteria were excluded."
        ),
    }
