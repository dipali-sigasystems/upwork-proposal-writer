
"""
Shared helper utilities for job suitability evaluation.

Responsibilities:
- Safely read data from dictionaries, Pydantic models, and ORM objects.
- Normalize skill names.
- Extract profile and project information.
- Clean and normalize text.
"""

import re
from collections.abc import Mapping
from typing import Any


# ---------------------------------------------------------------------
# Generic data extraction
# ---------------------------------------------------------------------

def get_value(
    obj: Any,
    key: str,
    default: Any = None,
) -> Any:
    """
    Read a value from a dictionary, Pydantic model, or ORM object.
    """
    if obj is None:
        return default

    if isinstance(obj, Mapping):
        return obj.get(key, default)

    return getattr(obj, key, default)


def get_first_value(
    obj: Any,
    keys: tuple[str, ...] | list[str],
    default: Any = None,
) -> Any:
    """
    Return the first available non-None value from multiple keys.
    """
    for key in keys:
        value = get_value(obj, key)

        if value is not None:
            return value

    return default


def to_list(value: Any) -> list:
    """
    Convert supported values into a list safely.
    """
    if value is None:
        return []

    if isinstance(value, list):
        return value

    if isinstance(value, (tuple, set)):
        return list(value)

    if isinstance(value, str):
        return [value] if value.strip() else []

    try:
        return list(value)
    except TypeError:
        return [value]


# ---------------------------------------------------------------------
# Text normalization
# ---------------------------------------------------------------------

def clean_text(value: Any) -> str:
    """
    Convert a value into clean, normalized text.
    """
    if value is None:
        return ""

    text = str(value).strip()

    text = re.sub(r"\s+", " ", text)

    return text


def normalize_text(value: Any) -> str:
    """
    Normalize text for case-insensitive comparison.
    """
    return clean_text(value).casefold()


def normalize_skill(value: Any) -> str:
    """
    Normalize skill names while preserving meaningful characters.

    Examples:
        Python       -> python
        React.js     -> react
        Node.js      -> node
        C++          -> c++
        C#           -> c#
        PostgreSQL   -> postgresql
    """
    skill = normalize_text(value)

    if not skill:
        return ""

    # Normalize common technology naming variations.
    aliases = {
        "react.js": "react",
        "reactjs": "react",
        "node.js": "node",
        "nodejs": "node",
        "vue.js": "vue",
        "vuejs": "vue",
        "next.js": "nextjs",
        "nextjs": "nextjs",
        "express.js": "express",
        "expressjs": "express",
        "postgres": "postgresql",
        "postgre sql": "postgresql",
        "mongo": "mongodb",
        "mongo db": "mongodb",
    }

    skill = re.sub(r"\s+", " ", skill)

    return aliases.get(skill, skill)


# ---------------------------------------------------------------------
# Skill extraction
# ---------------------------------------------------------------------

def extract_skill_name(skill: Any) -> str:
    """
    Extract skill name from a string, dictionary, Pydantic model,
    or ORM skill object.
    """
    if isinstance(skill, str):
        return clean_text(skill)

    value = get_first_value(
        skill,
        ("name", "skill_name", "title"),
        default="",
    )

    return clean_text(value)


def extract_skills(items: Any) -> list[str]:
    """
    Extract unique, non-empty skill names.
    """
    result = []
    seen = set()

    for item in to_list(items):
        name = extract_skill_name(item)

        if not name:
            continue

        normalized = normalize_skill(name)

        if normalized and normalized not in seen:
            seen.add(normalized)
            result.append(name)

    return result


# ---------------------------------------------------------------------
# Profile extraction
# ---------------------------------------------------------------------

def extract_profile_data(profile: Any) -> dict[str, Any]:
    """
    Extract relevant freelancer profile information.

    Supports dictionaries, Pydantic models, and ORM objects.
    """
    if profile is None:
        return {}

    skills = extract_skills(
        get_value(profile, "skills", [])
    )

    projects = to_list(
        get_value(profile, "projects", [])
    )

    return {
        "id": get_value(profile, "id"),
        "name": clean_text(
            get_value(profile, "name", "")
        ),
        "title": clean_text(
            get_value(profile, "title", "")
        ),
        "overview": clean_text(
            get_value(profile, "overview", "")
        ),
        "hourly_rate": get_value(
            profile,
            "hourly_rate",
        ),
        "experience_level": clean_text(
            get_value(profile, "experience_level", "")
        ),
        "skills": skills,
        "projects": projects,
        "total_jobs": get_value(
            profile,
            "total_jobs",
            0,
        ),
        "total_hours": get_value(
            profile,
            "total_hours",
            0,
        ),
        "job_success_score": get_value(
            profile,
            "job_success_score",
        ),
    }


# ---------------------------------------------------------------------
# Project extraction
# ---------------------------------------------------------------------

def extract_project_data(project: Any) -> dict[str, Any]:
    """
    Extract relevant portfolio project information.
    """
    if project is None:
        return {}

    skills = extract_skills(
        get_value(project, "skills", [])
    )

    description = get_first_value(
        project,
        (
            "project_description",
            "description",
            "overview",
        ),
        default="",
    )

    return {
        "id": get_value(project, "id"),
        "title": clean_text(
            get_value(project, "title", "")
        ),
        "role": clean_text(
            get_value(project, "role", "")
        ),
        "description": clean_text(description),
        "skills": skills,
        "live_url": get_value(project, "live_url"),
    }


def extract_projects(projects: Any) -> list[dict[str, Any]]:
    """
    Extract valid portfolio projects.
    """
    result = []

    for project in to_list(projects):
        data = extract_project_data(project)

        if data and (
            data["title"]
            or data["description"]
            or data["skills"]
        ):
            result.append(data)

    return result


# ---------------------------------------------------------------------
# Numeric helpers
# ---------------------------------------------------------------------

def safe_float(
    value: Any,
    default: float | None = None,
) -> float | None:
    """
    Safely convert a value to float.
    """
    if value is None or isinstance(value, bool):
        return default

    try:
        result = float(value)

        if result != result or result in (
            float("inf"),
            float("-inf"),
        ):
            return default

        return result

    except (TypeError, ValueError, OverflowError):
        return default


def clamp_score(
    score: Any,
    minimum: float = 0.0,
    maximum: float = 100.0,
) -> float:
    """
    Keep evaluation scores within the specified range.
    """
    value = safe_float(score, default=minimum)

    return max(minimum, min(maximum, value))
