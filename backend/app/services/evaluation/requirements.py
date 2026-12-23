
"""
Job requirement extraction utilities.

Responsibilities:
- Extract technical skills from job descriptions.
- Split job descriptions into meaningful requirements.
- Remove irrelevant filler text.
"""

import re
from typing import Any

from app.services.evaluation.helpers import (
    clean_text,
    normalize_skill,
    to_list,
)


# ---------------------------------------------------------------------
# Technical skill extraction
# ---------------------------------------------------------------------

TECH_SKILLS = {
    "python",
    "java",
    "javascript",
    "typescript",
    "c",
    "c++",
    "c#",
    "go",
    "golang",
    "rust",
    "php",
    "ruby",
    "swift",
    "kotlin",
    "dart",
    "react",
    "react native",
    "angular",
    "vue",
    "nextjs",
    "next.js",
    "node",
    "nodejs",
    "express",
    "fastapi",
    "django",
    "flask",
    "spring boot",
    "laravel",
    "fastify",
    "nestjs",
    "html",
    "css",
    "tailwind css",
    "bootstrap",
    "sql",
    "postgresql",
    "mysql",
    "sqlite",
    "mongodb",
    "redis",
    "firebase",
    "supabase",
    "elasticsearch",
    "dynamodb",
    "oracle",
    "sql server",
    "aws",
    "azure",
    "google cloud",
    "gcp",
    "docker",
    "kubernetes",
    "terraform",
    "jenkins",
    "github actions",
    "git",
    "linux",
    "machine learning",
    "deep learning",
    "artificial intelligence",
    "natural language processing",
    "nlp",
    "llm",
    "generative ai",
    "openai",
    "gemini",
    "langchain",
    "llamaindex",
    "pandas",
    "numpy",
    "scikit-learn",
    "tensorflow",
    "pytorch",
    "power bi",
    "tableau",
    "excel",
    "figma",
    "rest api",
    "graphql",
    "websocket",
    "microservices",
}


def _contains_skill(text: str, skill: str) -> bool:
    """
    Check whether a skill appears as a complete phrase.

    Avoids incorrect matches such as:
    - Java inside JavaScript
    - React inside React Native
    """
    escaped = re.escape(skill)

    pattern = (
        r"(?<![a-zA-Z0-9+#.])"
        + escaped
        + r"(?![a-zA-Z0-9+#.])"
    )

    return re.search(pattern, text, re.IGNORECASE) is not None


def extract_tech_skills(
    text: Any,
    additional_skills: Any = None,
) -> list[str]:
    """
    Extract known technical skills from text.

    Args:
        text: Job title or description.
        additional_skills: Optional extra skill names.

    Returns:
        Unique list of matching technical skills.
    """
    content = clean_text(text)

    if not content and not additional_skills:
        return []

    candidates = set(TECH_SKILLS)

    candidates.update(
        normalize_skill(skill)
        for skill in to_list(additional_skills)
        if normalize_skill(skill)
    )

    # Check longer phrases first.
    ordered_skills = sorted(
        candidates,
        key=len,
        reverse=True,
    )

    matched = []

    for skill in ordered_skills:
        if _contains_skill(content, skill):
            matched.append(skill)

    return sorted(
        set(matched),
        key=lambda item: item,
    )


# ---------------------------------------------------------------------
# Requirement splitting
# ---------------------------------------------------------------------

FILLER_PATTERNS = [
    r"^we are looking for\b",
    r"^we need\b",
    r"^we want\b",
    r"^the ideal candidate\b",
    r"^the successful candidate\b",
    r"^please apply\b",
    r"^about us\b",
    r"^job description\b",
    r"^responsibilities\b",
    r"^requirements\b",
    r"^qualifications\b",
]


def _is_filler(text: str) -> bool:
    """
    Determine whether a requirement line contains only a heading
    or generic filler.
    """
    normalized = text.casefold().strip()

    if not normalized:
        return True

    return any(
        re.match(pattern, normalized)
        for pattern in FILLER_PATTERNS
    )


def split_job_requirements(
    description: Any,
) -> list[str]:
    """
    Split a job description into meaningful requirement clauses.

    Supports:
    - Bullet points
    - Numbered lists
    - Newline-separated paragraphs
    - Plain text descriptions
    """
    content = clean_text(description)

    if not content:
        return []

    # Restore line boundaries before splitting.
    raw_text = str(description).replace("\r\n", "\n")

    lines = re.split(
        r"\n+|(?<=[.!?])\s+(?=[A-Z0-9])",
        raw_text,
    )

    requirements = []
    seen = set()

    for line in lines:
        line = clean_text(line)

        if not line:
            continue

        # Remove bullets and numbering.
        line = re.sub(
            r"^\s*(?:[-*•]+|\d+[.)])\s*",
            "",
            line,
        )

        line = clean_text(line)

        if len(line) < 8 or _is_filler(line):
            continue

        normalized = line.casefold()

        if normalized not in seen:
            seen.add(normalized)
            requirements.append(line)

    # Preserve the complete description if splitting produced nothing.
    if not requirements and len(content) >= 8:
        requirements.append(content)

    return requirements
