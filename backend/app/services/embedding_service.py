
"""
Embedding Service.

Responsibilities:
1. Generate embeddings using FastEmbed locally.
2. Use Hugging Face Inference API as a fallback.
3. Build structured text for profiles, jobs, and projects.
4. Calculate cosine similarity.
5. Save generated embeddings using the async repository.

Embedding model:
sentence-transformers/all-MiniLM-L6-v2

Embedding dimensions: 384
"""

from __future__ import annotations

import asyncio
import logging
import math
from threading import Lock
from typing import Any, Optional
from uuid import UUID

import httpx

from app.core.config import settings
from app.repositories.embedding_repository import EmbeddingRepository

from app.models.embedding import EMBEDDING_DIMENSION
logger = logging.getLogger(__name__)



_model = None
_model_lock = Lock()


class EmbeddingError(Exception):
    """Raised when embedding generation fails."""


# ---------------------------------------------------------
# MODEL LOADING
# ---------------------------------------------------------

def get_embedding_model():
    """
    Load FastEmbed model lazily.

    The model is loaded only once and reused.
    """

    global _model

    if _model is not None:
        return _model

    with _model_lock:
        if _model is not None:
            return _model

        try:
            from fastembed import TextEmbedding

            _model = TextEmbedding(
                model_name=settings.EMBEDDING_MODEL_NAME
            )

            logger.info("FastEmbed model loaded successfully.")

        except Exception as exc:
            logger.warning(
                "Could not load FastEmbed model: %s",
                exc,
            )

            return None

    return _model


# ---------------------------------------------------------
# EMBEDDING VALIDATION
# ---------------------------------------------------------

def validate_embedding(
    embedding: list[float],
) -> list[float]:
    """
    Validate embedding dimensions and values.
    """

    if len(embedding) != EMBEDDING_DIMENSION:
        raise EmbeddingError(
            f"Expected {EMBEDDING_DIMENSION} dimensions, "
            f"received {len(embedding)}."
        )

    if not all(math.isfinite(float(value)) for value in embedding):
        raise EmbeddingError(
            "Embedding contains invalid numeric values."
        )

    return [float(value) for value in embedding]


# ---------------------------------------------------------
# EMBEDDING GENERATION
# ---------------------------------------------------------

def generate_embedding(text: str) -> list[float]:
    """
    Generate embedding using FastEmbed.

    Falls back to Hugging Face if local generation fails.
    """

    if not text or not text.strip():
        raise EmbeddingError(
            "Cannot generate embedding from empty text."
        )

    clean_text = text.strip()

    # Strategy 1: Local FastEmbed
    model = get_embedding_model()

    if model is not None:
        try:
            embeddings = list(model.embed([clean_text]))

            if not embeddings:
                raise EmbeddingError(
                    "FastEmbed returned an empty result."
                )

            vector = validate_embedding(
                embeddings[0].tolist()
                if hasattr(embeddings[0], "tolist")
                else list(embeddings[0])
            )

            return normalize_embedding(vector)

        except Exception as exc:
            logger.warning(
                "Local embedding generation failed: %s",
                exc,
            )

    # Strategy 2: Hugging Face fallback
    if settings.HF_TOKEN:
        try:
            vector = generate_huggingface_embedding(clean_text)
            return normalize_embedding(vector)

        except Exception as exc:
            logger.exception(
                "Hugging Face embedding generation failed."
            )
            raise EmbeddingError(
                "Both embedding providers failed."
            ) from exc

    raise EmbeddingError(
        "Embedding generation failed. "
        "FastEmbed unavailable and HF_TOKEN not configured."
    )


def normalize_embedding(
    embedding: list[float],
) -> list[float]:
    """
    Normalize embedding using L2 normalization.
    """

    vector = validate_embedding(embedding)

    magnitude = math.sqrt(
        sum(value * value for value in vector)
    )

    if magnitude == 0:
        raise EmbeddingError(
            "Cannot normalize a zero embedding."
        )

    return [
        value / magnitude
        for value in vector
    ]


def generate_huggingface_embedding(
    text: str,
) -> list[float]:
    """
    Generate embedding through Hugging Face Inference API.
    """

    url = (
        "https://router.huggingface.co/hf-inference/models/"
        f"{settings.EMBEDDING_MODEL_NAME}"
        "/pipeline/feature-extraction"
    )

    headers = {
        "Authorization": f"Bearer {settings.HF_TOKEN}",
        "Content-Type": "application/json",
    }

    response = httpx.post(
        url,
        headers=headers,
        json={"inputs": text},
        timeout=60.0,
    )

    response.raise_for_status()

    result = response.json()

    # Convert response into a Python list.
    if not isinstance(result, list) or not result:
        raise EmbeddingError(
            "Invalid Hugging Face response."
        )

    # Handle [1, 384] or [tokens, 384] output.
    if isinstance(result[0], list):
        if len(result) == 1:
            result = result[0]
        else:
            # Mean pooling for token-level embeddings.
            if any(
                not isinstance(row, list)
                or len(row) != EMBEDDING_DIMENSION
                for row in result
            ):
                raise EmbeddingError(
                    "Invalid token embedding dimensions."
                )

            result = [
                sum(float(row[i]) for row in result)
                / len(result)
                for i in range(EMBEDDING_DIMENSION)
            ]

    return validate_embedding(
        [float(value) for value in result]
    )


# ---------------------------------------------------------
# PROFILE TEXT BUILDER
# ---------------------------------------------------------

def build_profile_text(profile: Any) -> str:
    """
    Build searchable text from freelancer profile.
    """

    parts = []

    fields = [
        ("Name", getattr(profile, "name", None)),
        ("Title", getattr(profile, "title", None)),
        ("Overview", getattr(profile, "overview", None)),
        ("Category", getattr(profile, "category", None)),
        (
            "Experience Level",
            getattr(profile, "experience_level", None),
        ),
        (
            "Additional Information",
            getattr(profile, "additional_information", None),
        ),
    ]

    for label, value in fields:
        if value:
            parts.append(f"{label}: {value}")

    skills = getattr(profile, "skills", None) or []

    skill_names = []

    for skill in skills:
        if isinstance(skill, str):
            skill_names.append(skill)

        elif getattr(skill, "name", None):
            skill_names.append(skill.name)

    if skill_names:
        parts.append(
            "Skills: " + ", ".join(skill_names)
        )

    return "\n".join(parts)


# ---------------------------------------------------------
# JOB TEXT BUILDER
# ---------------------------------------------------------


def build_job_text(
    job_title: str,
    job_description: str,
    category: str | None = None,
    experience_level: Any = None,
    project_duration: str | None = None,
) -> str:
    """Build meaningful text for job embedding."""

    parts = [
        f"Job Title: {job_title}",
        f"Job Description: {job_description}",
    ]

    if category:
        parts.append(f"Category: {category}")

    if experience_level:
        parts.append(f"Experience Level: {experience_level}")

    if project_duration:
        parts.append(f"Project Duration: {project_duration}")

    return "\n".join(parts)



# ---------------------------------------------------------
# PROJECT TEXT BUILDER
# ---------------------------------------------------------

def build_project_text(
    title: str,
    role: Optional[str] = None,
    project_description: Optional[str] = None,
    skills: Optional[list[Any]] = None,
    project_overview: Optional[str] = None,
    related_builds: Optional[list[str]] = None,
    **kwargs,
) -> str:
    """
    Build searchable text from portfolio project.
    """

    parts = []

    if title:
        parts.append(f"Project Title: {title}")

    if role:
        parts.append(f"Role: {role}")

    if project_description:
        parts.append(
            f"Project Description: {project_description}"
        )

    if project_overview:
        parts.append(
            f"Project Overview: {project_overview}"
        )

    if skills:
        skill_names = []

        for skill in skills:
            if isinstance(skill, str):
                skill_names.append(skill)

            elif getattr(skill, "name", None):
                skill_names.append(skill.name)

        if skill_names:
            parts.append(
                "Technologies: " + ", ".join(skill_names)
            )

    if related_builds:
        parts.append(
            "Related Builds: " + ", ".join(related_builds)
        )

    return "\n".join(parts)


# ---------------------------------------------------------
# COSINE SIMILARITY
# ---------------------------------------------------------

def calculate_cosine_similarity(
    vec_a: list[float],
    vec_b: list[float],
) -> float:
    """
    Calculate cosine similarity between two vectors.
    """

    if len(vec_a) != len(vec_b):
        raise ValueError(
            "Embedding dimensions must be equal."
        )

    dot_product = sum(
        a * b for a, b in zip(vec_a, vec_b)
    )

    magnitude_a = math.sqrt(
        sum(a * a for a in vec_a)
    )

    magnitude_b = math.sqrt(
        sum(b * b for b in vec_b)
    )

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    return dot_product / (
        magnitude_a * magnitude_b
    )


# ---------------------------------------------------------
# ASYNC EMBEDDING SERVICE
# ---------------------------------------------------------


class EmbeddingService:
    """
    Coordinates embedding generation and database storage.

    Embedding generation runs in a worker thread.
    Database operations use AsyncSession through the repository.
    """

    def __init__(self, db):
        self.repository = EmbeddingRepository(db)

    async def generate_profile_embedding(
        self,
        profile: Any,
    ) -> list[float]:

        text = build_profile_text(profile)

        embedding = await asyncio.to_thread(
            generate_embedding,
            text,
        )

        result = await self.repository.update_profile_embedding(
            profile.id,
            embedding,
        )

        if result is None:
            raise EmbeddingError(
                f"Profile {profile.id} not found."
            )

        return embedding

    async def generate_job_embedding(
        self,
        job: Any,
    ) -> list[float]:
        """Generate and save embedding for a job."""

        text = build_job_text(
            job_title=job.title,
            job_description=job.description,
            category=job.category,
            experience_level=job.experience_level,
            project_duration=job.project_duration,
        )

        embedding = await asyncio.to_thread(
            generate_embedding,
            text,
        )

        result = await self.repository.update_job_embedding(
            job.id,
            embedding,
        )

        if result is None:
            raise EmbeddingError(
                f"Job {job.id} not found."
            )

        return embedding

    async def generate_project_embedding(
        self,
        project: Any,
    ) -> list[float]:
        """Generate and save embedding for a project."""

        text = build_project_text(
            title=getattr(project, "title", ""),
            role=getattr(project, "role", None),
            project_description=getattr(
                project,
                "project_description",
                None,
            ),
            skills=getattr(project, "skills", None),
        )

        embedding = await asyncio.to_thread(
            generate_embedding,
            text,
        )

        result = await self.repository.update_project_embedding(
            project.id,
            embedding,
        )

        if result is None:
            raise EmbeddingError(
                f"Project {project.id} not found."
            )

        return embedding
