
"""
Embedding Repository.

Handles database operations for profile, project,
and job embeddings.

Embeddings are stored directly in their respective tables.
"""

from __future__ import annotations

import math
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.embedding import EMBEDDING_DIMENSION
from app.models.profile import Profile
from app.models.project import Project
from app.models.job import Job


class EmbeddingRepository:
    """Repository for managing AI embeddings."""

    def __init__(self, db: AsyncSession):
        self.db = db

    @staticmethod
    def _validate_embedding(embedding: list[float]) -> None:
        """Validate embedding dimensions and values."""

        if not isinstance(embedding, list):
            raise TypeError("Embedding must be a list of floats.")

        if len(embedding) != EMBEDDING_DIMENSION:
            raise ValueError(
                f"Expected {EMBEDDING_DIMENSION} dimensions, "
                f"received {len(embedding)}."
            )

        if not all(
            isinstance(value, (int, float))
            and math.isfinite(value)
            for value in embedding
        ):
            raise ValueError(
                "Embedding must contain only finite numeric values."
            )

    # --------------------------------------------------
    # Profile Embeddings
    # --------------------------------------------------

    async def update_profile_embedding(
        self,
        profile_id: UUID,
        embedding: list[float],
    ) -> Optional[Profile]:
        """Save or update a profile embedding."""

        self._validate_embedding(embedding)

        result = await self.db.execute(
            select(Profile).where(Profile.id == profile_id)
        )

        profile = result.scalar_one_or_none()

        if profile is None:
            return None

        profile.embedding = embedding

        await self.db.flush()

        return profile

    async def get_profile_embedding(
        self,
        profile_id: UUID,
    ) -> Optional[list[float]]:
        """Retrieve a profile embedding."""

        result = await self.db.execute(
            select(Profile.embedding).where(
                Profile.id == profile_id
            )
        )

        return result.scalar_one_or_none()

    async def delete_profile_embedding(
        self,
        profile_id: UUID,
    ) -> bool:
        """Remove a profile embedding."""

        result = await self.db.execute(
            select(Profile).where(Profile.id == profile_id)
        )

        profile = result.scalar_one_or_none()

        if profile is None:
            return False

        profile.embedding = None

        await self.db.flush()

        return True

    # --------------------------------------------------
    # Project Embeddings
    # --------------------------------------------------

    async def update_project_embedding(
        self,
        project_id: UUID,
        embedding: list[float],
    ) -> Optional[Project]:
        """Save or update a project embedding."""

        self._validate_embedding(embedding)

        result = await self.db.execute(
            select(Project).where(Project.id == project_id)
        )

        project = result.scalar_one_or_none()

        if project is None:
            return None

        project.embedding = embedding

        await self.db.flush()

        return project

    async def get_project_embedding(
        self,
        project_id: UUID,
    ) -> Optional[list[float]]:
        """Retrieve a project embedding."""

        result = await self.db.execute(
            select(Project.embedding).where(
                Project.id == project_id
            )
        )

        return result.scalar_one_or_none()

    async def delete_project_embedding(
        self,
        project_id: UUID,
    ) -> bool:
        """Remove a project embedding."""

        result = await self.db.execute(
            select(Project).where(Project.id == project_id)
        )

        project = result.scalar_one_or_none()

        if project is None:
            return False

        project.embedding = None

        await self.db.flush()

        return True

    # --------------------------------------------------
    # Job Embeddings
    # --------------------------------------------------

    async def update_job_embedding(
        self,
        job_id: UUID,
        embedding: list[float],
    ) -> Optional[Job]:
        """Save or update a job embedding."""

        self._validate_embedding(embedding)

        result = await self.db.execute(
            select(Job).where(Job.id == job_id)
        )

        job = result.scalar_one_or_none()

        if job is None:
            return None

        job.embedding = embedding

        await self.db.flush()

        return job

    async def get_job_embedding(
        self,
        job_id: UUID,
    ) -> Optional[list[float]]:
        """Retrieve a job embedding."""

        result = await self.db.execute(
            select(Job.embedding).where(
                Job.id == job_id
            )
        )

        return result.scalar_one_or_none()

    async def delete_job_embedding(
        self,
        job_id: UUID,
    ) -> bool:
        """Remove a job embedding."""

        result = await self.db.execute(
            select(Job).where(Job.id == job_id)
        )

        job = result.scalar_one_or_none()

        if job is None:
            return False

        job.embedding = None

        await self.db.flush()

        return True
