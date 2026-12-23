
"""
Embedding configuration and shared constants.

Embeddings are stored directly in the profiles, projects,
and jobs tables using PostgreSQL pgvector.
"""

from pgvector.sqlalchemy import Vector

# Embedding model configuration
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# Model produces 384-dimensional vectors
EMBEDDING_DIMENSION = 384


def get_embedding_column():
    """
    Return a pgvector column type using the configured dimension.
    """
    return Vector(EMBEDDING_DIMENSION)
