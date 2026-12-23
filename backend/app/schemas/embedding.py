
"""
Embedding Schemas.

Defines request and response schemas for AI embedding operations.
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class EmbeddingGenerateRequest(BaseModel):
    """Request schema for generating an embedding."""

    content: str = Field(
        ...,
        min_length=1,
        description="Text content used to generate the embedding.",
    )


class EmbeddingResponse(BaseModel):
    """Response schema containing embedding metadata."""

    entity_id: UUID = Field(
        ...,
        description="ID of the profile, project, or job.",
    )

    entity_type: str = Field(
        ...,
        description="Type of entity: profile, project, or job.",
    )

    model_name: str = Field(
        ...,
        description="Embedding model used for generation.",
    )

    dimensions: int = Field(
        ...,
        description="Number of dimensions in the embedding vector.",
    )

    is_generated: bool = Field(
        default=True,
        description="Whether embedding generation succeeded.",
    )


class EmbeddingDetailResponse(EmbeddingResponse):
    """Detailed embedding response."""

    created_at: datetime | None = None
    updated_at: datetime | None = None


class EmbeddingVectorResponse(BaseModel):
    """Response schema for retrieving an embedding vector."""

    entity_id: UUID
    entity_type: str

    embedding: list[float] = Field(
        ...,
        description="Generated numerical embedding vector.",
    )

    dimensions: int


class EmbeddingGenerationResult(BaseModel):
    """Internal result schema for embedding generation."""

    entity_id: UUID
    entity_type: str
    model_name: str
    dimensions: int
    success: bool = True
    message: str | None = None

    model_config = ConfigDict(from_attributes=True)
