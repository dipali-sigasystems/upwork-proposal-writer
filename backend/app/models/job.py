
from typing import TYPE_CHECKING

from pgvector.sqlalchemy import Vector

from sqlalchemy import (
    Enum,
    Float,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import (
    Base,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)
from app.models.enums import ExperienceLevel, JobStatus


if TYPE_CHECKING:
    from app.models.matching import MatchResult
    from app.models.proposal import Proposal


class Job(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    Base,
):
    """Represents an Upwork job description."""

    __tablename__ = "jobs"

    # -----------------------------------------------------
    # Job Information
    # -----------------------------------------------------

    title: Mapped[str] = mapped_column(
        String(300),
        nullable=False,
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # -----------------------------------------------------
    # Budget Information
    # -----------------------------------------------------

    budget_min: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    budget_max: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    hourly_rate_min: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    hourly_rate_max: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    # -----------------------------------------------------
    # Job Requirements
    # -----------------------------------------------------

    experience_level: Mapped[ExperienceLevel | None] = mapped_column(
        Enum(
            ExperienceLevel,
            name="experience_level_enum",
        ),
        nullable=True,
    )

    project_duration: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    category: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    upwork_job_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    # -----------------------------------------------------
    # Status
    # -----------------------------------------------------

    status: Mapped[JobStatus] = mapped_column(
        Enum(
            JobStatus,
            name="job_status_enum",
        ),
        default=JobStatus.DRAFT,
        nullable=False,
    )

    # -----------------------------------------------------
    # AI Embedding
    # -----------------------------------------------------

    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(384),
        nullable=True,
    )

    # -----------------------------------------------------
    # Relationships
    # -----------------------------------------------------

    matches: Mapped[list["MatchResult"]] = relationship(
        back_populates="job",
        cascade="all, delete-orphan",
    )

    proposals: Mapped[list["Proposal"]] = relationship(
        back_populates="job",
        cascade="all, delete-orphan",
    )
