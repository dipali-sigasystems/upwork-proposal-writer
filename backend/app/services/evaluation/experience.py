
"""
Freelancer experience evaluation.

Responsibilities:
- Compare job requirements with freelancer experience.
- Calculate semantic similarity.
- Identify the strongest matching experience.
- Return an explainable experience score.
"""

from typing import Any

import numpy as np

from app.services.evaluation.helpers import (
    clean_text,
    extract_profile_data,
)
from app.services.evaluation.matching import (
    embed_texts,
    cosine_similarity_matrix,
)


def evaluate_experience(
    job_description: str,
    freelancer: Any,
    requirements: list[str] | None = None,
) -> dict[str, Any]:
    """
    Evaluate freelancer experience against a job.

    Args:
        job_description: Job description.
        freelancer: Freelancer dictionary, Pydantic model, or ORM object.
        requirements: Optional individual job requirements.

    Returns:
        Experience evaluation result.
    """

    profile = extract_profile_data(freelancer)

    experience_texts = []

    # Freelancer professional title.
    if profile.get("title"):
        experience_texts.append(profile["title"])

    # Freelancer overview.
    if profile.get("overview"):
        experience_texts.append(profile["overview"])

    # Relevant skills.
    if profile.get("skills"):
        experience_texts.append(
            "Technical skills: "
            + ", ".join(profile["skills"])
        )

    # Avoid evaluating empty experience.
    experience_texts = [
        clean_text(text)
        for text in experience_texts
        if clean_text(text)
    ]

    if not experience_texts:
        return {
            "score": None,
            "similarity": None,
            "matched_requirements": [],
            "unmatched_requirements": [],
            "best_match": None,
            "unavailable": True,
            "note": "Freelancer experience information is unavailable.",
        }

    job_requirements = [
        clean_text(item)
        for item in (requirements or [])
        if clean_text(item)
    ]

    # Use the job description when individual requirements
    # have not been supplied.
    if not job_requirements:
        description = clean_text(job_description)

        if description:
            job_requirements = [description]

    if not job_requirements:
        return {
            "score": None,
            "similarity": None,
            "matched_requirements": [],
            "unmatched_requirements": [],
            "best_match": None,
            "unavailable": True,
            "note": "Job requirements are unavailable.",
        }

    try:
        requirement_embeddings = embed_texts(
            job_requirements
        )

        experience_embeddings = embed_texts(
            experience_texts
        )

        similarity_matrix = cosine_similarity_matrix(
            requirement_embeddings,
            experience_embeddings,
        )

    except (ValueError, RuntimeError) as exc:
        return {
            "score": None,
            "similarity": None,
            "matched_requirements": [],
            "unmatched_requirements": job_requirements,
            "best_match": None,
            "unavailable": True,
            "note": f"Experience matching failed: {exc}",
        }

    matched_requirements = []
    unmatched_requirements = []

    requirement_scores = []

    # Similarity threshold is configurable.
    similarity_threshold = 0.35

    for index, requirement in enumerate(job_requirements):
        best_index = int(
            np.argmax(similarity_matrix[index])
        )

        similarity = float(
            similarity_matrix[index][best_index]
        )

        requirement_scores.append(similarity)

        result = {
            "requirement": requirement,
            "matched_experience": experience_texts[best_index],
            "similarity": round(similarity, 4),
        }

        if similarity >= similarity_threshold:
            matched_requirements.append(result)
        else:
            unmatched_requirements.append(result)

    # Average similarity is normalized to a 0-100 score.
    average_similarity = float(
        np.mean(requirement_scores)
    )

    score = round(
        max(0.0, min(100.0, average_similarity * 100)),
        2,
    )

    best_match_index = int(
        np.argmax(requirement_scores)
    )

    best_match = matched_requirements[0] if matched_requirements else None

    if matched_requirements:
        best_match = max(
            matched_requirements,
            key=lambda item: item["similarity"],
        )

    return {
        "score": score,
        "similarity": round(average_similarity, 4),
        "matched_requirements": matched_requirements,
        "unmatched_requirements": unmatched_requirements,
        "best_match": best_match,
        "unavailable": False,
        "note": (
            f"Matched {len(matched_requirements)} of "
            f"{len(job_requirements)} experience requirements."
        ),
    }
