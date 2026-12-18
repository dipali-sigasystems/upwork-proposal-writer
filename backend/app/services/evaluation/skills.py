
"""
Freelancer skill evaluation.

Responsibilities:
- Normalize freelancer and job skill names.
- Identify matched, missing, and additional skills.
- Calculate skill match percentage.
- Handle missing skill information safely.
"""

from typing import Any

from app.services.evaluation.helpers import (
    extract_skills,
    normalize_skill,
)
from app.services.evaluation.requirements import extract_tech_skills


def evaluate_skills(
    freelancer_skills: Any,
    required_skills: Any,
    job_description: str | None = None,
) -> dict[str, Any]:
    """
    Evaluate freelancer skills against job requirements.

    Args:
        freelancer_skills:
            Freelancer skills as strings, dictionaries, or ORM objects.

        required_skills:
            Required job skills.

        job_description:
            Optional job description. Technical skills are extracted
            from it only when required_skills is empty.

    Returns:
        Dictionary containing:
        - score
        - matched_skills
        - missing_skills
        - additional_skills
        - total_required
        - total_matched
        - unavailable
        - note
    """

    freelancer_skill_names = extract_skills(
        freelancer_skills
    )

    required_skill_names = extract_skills(
        required_skills
    )

    # Extract requirements from the job description only when
    # explicit required skills were not provided.
    if not required_skill_names and job_description:
        required_skill_names = extract_tech_skills(
            job_description
        )

    freelancer_map = {
        normalize_skill(skill): skill
        for skill in freelancer_skill_names
        if normalize_skill(skill)
    }

    required_map = {
        normalize_skill(skill): skill
        for skill in required_skill_names
        if normalize_skill(skill)
    }

    # No requirements means that skill compatibility cannot
    # be evaluated reliably.
    if not required_map:
        return {
            "score": None,
            "matched_skills": [],
            "missing_skills": [],
            "additional_skills": freelancer_skill_names,
            "total_required": 0,
            "total_matched": 0,
            "unavailable": True,
            "note": "No technical skill requirements were provided.",
        }

    matched_keys = (
        set(required_map)
        & set(freelancer_map)
    )

    missing_keys = (
        set(required_map)
        - set(freelancer_map)
    )

    additional_keys = (
        set(freelancer_map)
        - set(required_map)
    )

    matched_skills = [
        required_map[key]
        for key in sorted(matched_keys)
    ]

    missing_skills = [
        required_map[key]
        for key in sorted(missing_keys)
    ]

    additional_skills = [
        freelancer_map[key]
        for key in sorted(additional_keys)
    ]

    total_required = len(required_map)
    total_matched = len(matched_keys)

    score = round(
        (total_matched / total_required) * 100,
        2,
    )

    return {
        "score": score,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "additional_skills": additional_skills,
        "total_required": total_required,
        "total_matched": total_matched,
        "unavailable": False,
        "note": (
            f"Matched {total_matched} of "
            f"{total_required} required skills."
        ),
    }
