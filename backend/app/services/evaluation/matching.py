
"""
Semantic matching utilities for job suitability evaluation.

Responsibilities:
- Generate embeddings using the existing embedding service.
- Calculate cosine similarity.
- Match job requirements against freelancer experience and portfolio text.
"""

from typing import Any, Sequence

import numpy as np

from app.services.embedding_service import generate_embedding
from app.services.evaluation.helpers import clean_text


# ---------------------------------------------------------------------
# Embedding generation
# ---------------------------------------------------------------------

def embed_texts(texts: Sequence[str]) -> np.ndarray:
    """
    Generate embeddings for multiple texts.

    Uses the existing embedding_service.generate_embedding()
    function to keep embedding behavior consistent across the app.

    Returns:
        A 2D NumPy array with shape (number_of_texts, embedding_dimension).

    Raises:
        ValueError: If an embedding is empty or dimensions differ.
    """
    cleaned_texts = [
        clean_text(text)
        for text in texts
    ]

    if not cleaned_texts:
        return np.empty((0, 0), dtype=np.float32)

    embeddings = []

    for text in cleaned_texts:
        if not text:
            raise ValueError(
                "Cannot generate an embedding for empty text."
            )

        embedding = generate_embedding(text)

        if embedding is None:
            raise ValueError(
                f"Embedding generation failed for text: {text[:80]!r}"
            )

        vector = np.asarray(
            embedding,
            dtype=np.float32,
        ).reshape(-1)

        if vector.size == 0:
            raise ValueError(
                "Embedding service returned an empty vector."
            )

        if not np.all(np.isfinite(vector)):
            raise ValueError(
                "Embedding contains invalid numeric values."
            )

        embeddings.append(vector)

    dimensions = {
        vector.size
        for vector in embeddings
    }

    if len(dimensions) != 1:
        raise ValueError(
            "Embedding dimensions do not match: "
            f"{sorted(dimensions)}"
        )

    return np.vstack(embeddings)


# Backward-compatible private alias.
_embed_texts = embed_texts


# ---------------------------------------------------------------------
# Cosine similarity
# ---------------------------------------------------------------------

def cosine_similarity_matrix(
    embeddings_a: np.ndarray,
    embeddings_b: np.ndarray,
) -> np.ndarray:
    """
    Calculate pairwise cosine similarity between two embedding matrices.

    Returns:
        Matrix with shape (len(embeddings_a), len(embeddings_b)).
    """
    a = np.asarray(
        embeddings_a,
        dtype=np.float32,
    )

    b = np.asarray(
        embeddings_b,
        dtype=np.float32,
    )

    if a.ndim != 2 or b.ndim != 2:
        raise ValueError(
            "Both embedding inputs must be 2D arrays."
        )

    if a.shape[1] != b.shape[1]:
        raise ValueError(
            "Embedding dimensions must match."
        )

    if a.shape[0] == 0 or b.shape[0] == 0:
        return np.zeros(
            (a.shape[0], b.shape[0]),
            dtype=np.float32,
        )

    if not np.all(np.isfinite(a)) or not np.all(np.isfinite(b)):
        raise ValueError(
            "Embedding matrices contain invalid numeric values."
        )

    a_norm = np.linalg.norm(
        a,
        axis=1,
        keepdims=True,
    )

    b_norm = np.linalg.norm(
        b,
        axis=1,
        keepdims=True,
    )

    # Avoid division by zero for zero vectors.
    a_normalized = np.divide(
        a,
        a_norm,
        out=np.zeros_like(a),
        where=a_norm > 0,
    )

    b_normalized = np.divide(
        b,
        b_norm,
        out=np.zeros_like(b),
        where=b_norm > 0,
    )

    similarities = a_normalized @ b_normalized.T

    return np.clip(
        similarities,
        -1.0,
        1.0,
    )


# ---------------------------------------------------------------------
# Requirement matching
# ---------------------------------------------------------------------

def match_requirements(
    requirements: Sequence[str],
    candidate_texts: Sequence[str],
) -> list[dict[str, Any]]:
    """
    Match each job requirement against candidate experience or project text.

    Each requirement is matched to its most semantically similar
    candidate text.

    Returns:
        A list containing requirement, best_match, and similarity.
    """
    requirements = [
        clean_text(item)
        for item in requirements
        if clean_text(item)
    ]

    candidate_texts = [
        clean_text(item)
        for item in candidate_texts
        if clean_text(item)
    ]

    if not requirements or not candidate_texts:
        return []

    requirement_embeddings = embed_texts(requirements)
    candidate_embeddings = embed_texts(candidate_texts)

    similarities = cosine_similarity_matrix(
        requirement_embeddings,
        candidate_embeddings,
    )

    results = []

    for index, requirement in enumerate(requirements):
        best_index = int(
            np.argmax(similarities[index])
        )

        results.append({
            "requirement": requirement,
            "best_match": candidate_texts[best_index],
            "similarity": float(
                similarities[index][best_index]
            ),
        })

    return results


# ---------------------------------------------------------------------
# Best-match helper
# ---------------------------------------------------------------------

def find_best_match(
    query: str,
    candidates: Sequence[str],
) -> dict[str, Any] | None:
    """
    Find the best semantic match for one query.

    Returns None when no valid candidates are provided.
    """
    query = clean_text(query)

    valid_candidates = [
        clean_text(candidate)
        for candidate in candidates
        if clean_text(candidate)
    ]

    if not query or not valid_candidates:
        return None

    results = match_requirements(
        [query],
        valid_candidates,
    )

    return results[0] if results else None
