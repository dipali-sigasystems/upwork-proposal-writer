
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    Column,
    Enum,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
    Float,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import ProposalStatus, ProposalTone


# Import related models only for type checking.
# This avoids circular import problems at runtime.
if TYPE_CHECKING:
    from app.models.job import Job
    from app.models.profile import Profile
    from app.models.portfolio import Project


# Association table for the many-to-many relationship
# between proposals and portfolio projects.
proposal_projects = Table(
    "proposal_projects",
    Base.metadata,
    Column(
        "proposal_id",
        ForeignKey("proposals.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "project_id",
        ForeignKey("projects.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Proposal(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Represents an AI-generated Upwork proposal."""

    __tablename__ = "proposals"

    # A job cannot have two proposals with the same version number.
    __table_args__ = (
        UniqueConstraint(
            "job_id",
            "version",
            name="uq_proposal_job_version",
        ),
    )

    # Job for which this proposal is generated.
    # Each proposal belongs to one job.
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Freelancer profile used to generate this proposal.
    # RESTRICT prevents deleting a profile that has proposals.
    profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("profiles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    # Version number of the proposal.
    # Defaults to version 1.
    version: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
    )

    # Complete proposal content written for the Upwork job.
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # Opening sentence or hook used to attract the client's attention.
    opening_hook: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # Writing tone used when generating the proposal.
    # Example: professional, friendly, conversational, technical.
    tone: Mapped[ProposalTone] = mapped_column(
        Enum(ProposalTone, name="proposal_tone_enum"),
        default=ProposalTone.PROFESSIONAL,
        nullable=False,
    )

    # Current status of the proposal.
    # Example: generated, edited, submitted, hired, rejected.
    status: Mapped[ProposalStatus] = mapped_column(
        Enum(ProposalStatus, name="proposal_status_enum"),
        default=ProposalStatus.GENERATED,
        nullable=False,
    )

    # Name of the AI model used to generate the proposal.
    ai_model: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    # Version of the prompt template used for generation.
    prompt_version: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    # Stores AI generation settings in JSON format.
    # Example: temperature, max_tokens.
    # Never store API keys or secrets here.
    generation_parameters: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    # Optional quality score assigned to the proposal.
    quality_score: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    # Additional notes written by the freelancer.
    user_notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationship with Job.
    # Connects this proposal to its corresponding job.
    job: Mapped["Job"] = relationship(back_populates="proposals")

    # Relationship with Profile.
    # Connects this proposal to the freelancer profile.
    profile: Mapped["Profile"] = relationship()

    # Many-to-many relationship with portfolio projects.
    # One proposal can reference multiple projects,
    # and one project can be used in multiple proposals.
    projects: Mapped[list["Project"]] = relationship(
        secondary=proposal_projects,
    )
