
"""
Portfolio evaluation module.

Responsibilities:
- Evaluate portfolio projects against job requirements.
- Calculate semantic similarity.
- Calculate project skill overlap.
- Rank portfolio projects by relevance.
- Identify the best-matching project.
"""

from typing import Any

import numpy as np

from app.services.evaluation.helpers import (
    clean_text,
    extract_projects,
    normalize_skill,
)
from app.services.evaluation.matching import (
    embed_texts,
    cosine_similarity_matrix,
)


def evaluate_portfolio(
    projects: Any,
    job_description: str,
    required_skills: list[str] | None = None,
    requirements: list[str] | None = None,
    top_k: int = 5,
) -> dict[str, Any]:
    """
    Evaluate freelancer portfolio relevance.

    Args:
        projects: Freelancer portfolio projects.
        job_description: Current job description.
        required_skills: Technical skills required by the job.
        requirements: Individual job requirements.
        top_k: Maximum number of projects to return.

    Returns:
        Portfolio evaluation result.
    """

    project_data = extract_projects(projects)

    job_description = clean_text(job_description)

    required_skills = [
        clean_text(skill)
        for skill in (required_skills or [])
        if clean_text(skill)
    ]

    requirements = [
        clean_text(item)
        for item in (requirements or [])
        if clean_text(item)
    ]

    if not project_data:
        return {
            "score": None,
            "best_project": None,
            "matched_projects": [],
            "project_count": 0,
            "unavailable": True,
            "note": "No portfolio projects are available.",
        }

    if not job_description and not requirements:
        return {
            "score": None,
            "best_project": None,
            "matched_projects": [],
            "project_count": len(project_data),
            "unavailable": True,
            "note": "Job information is unavailable.",
        }

    # Build meaningful project text.
    project_texts = []

    for project in project_data:
        parts = [
            project.get("title", ""),
            project.get("role", ""),
            project.get("description", ""),
            " ".join(project.get("skills", [])),
        ]

        project_texts.append(
            " ".join(
                part
                for part in parts
                if part
            )
        )

    job_text = " ".join(
        [job_description] + requirements
    ).strip()

    if not job_text:
        job_text = job_description

    try:
        job_embedding = embed_texts([job_text])

        project_embeddings = embed_texts(
            project_texts
        )

        similarities = cosine_similarity_matrix(
            job_embedding,
            project_embeddings,
        )[0]

    except (ValueError, RuntimeError) as exc:
        return {
            "score": None,
            "best_project": None,
            "matched_projects": [],
            "project_count": len(project_data),
            "unavailable": True,
            "note": f"Portfolio matching failed: {exc}",
        }

    # Normalize required skills once.
    required_skill_set = {
        normalize_skill(skill)
        for skill in required_skills
        if normalize_skill(skill)
    }

    results = []

    for index, project in enumerate(project_data):
        project_skill_set = {
            normalize_skill(skill)
            for skill in project.get("skills", [])
            if normalize_skill(skill)
        }

        matched_skills = sorted(
            required_skill_set & project_skill_set
        )

        missing_skills = sorted(
            required_skill_set - project_skill_set
        )

        if required_skill_set:
            skill_score = (
                len(matched_skills)
                / len(required_skill_set)
            ) * 100
        else:
            skill_score = None

        semantic_score = float(
            np.clip(similarities[index], 0.0, 1.0)
            * 100
        )

        # If skill requirements exist, combine semantic relevance
        # and skill overlap. Otherwise use semantic relevance alone.
        if skill_score is not None:
            project_score = (
                semantic_score * 0.70
                + skill_score * 0.30
            )
        else:
            project_score = semantic_score

        results.append({
            "id": project.get("id"),
            "title": project.get("title"),
            "role": project.get("role"),
            "description": project.get("description"),
            "skills": project.get("skills", []),
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "semantic_score": round(semantic_score, 2),
            "skill_score": (
                round(skill_score, 2)
                if skill_score is not None
                else None
            ),
            "score": round(project_score, 2),
            "live_url": project.get("live_url"),
        })

    # Rank projects from highest to lowest relevance.
    results.sort(
        key=lambda item: item["score"],
        reverse=True,
    )

    best_project = results[0] if results else None

    # Overall portfolio score is based on the best relevant projects,
    # not every project in the freelancer's portfolio.
    selected_projects = results[:max(1, top_k)]

    portfolio_score = round(
        float(
            np.mean([
                item["score"]
                for item in selected_projects
            ])
        ),
        2,
    )

    return {
        "score": portfolio_score,
        "best_project": best_project,
        "matched_projects": selected_projects,
        "project_count": len(project_data),
        "unavailable": False,
        "note": (
            f"Evaluated {len(project_data)} portfolio projects. "
            f"Returned the top {len(selected_projects)} matches."
        ),
    }
