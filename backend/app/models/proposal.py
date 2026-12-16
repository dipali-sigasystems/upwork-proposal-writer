
import uuid
from typing import TYPE_CHECKING
from sqlalchemy import Float
from sqlalchemy.dialects.postgresql import JSONB

from sqlalchemy import (
    Column,
    Enum,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import ProposalStatus, ProposalTone

if TYPE_CHECKING:
    from app.models.job import Job
    from app.models.profile import Profile
    from app.models.portfolio import Project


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

    __table_args__ = (
        UniqueConstraint(
            "job_id",
            "version",
            name="uq_proposal_job_version",
        ),
    )

    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("profiles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    version: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    opening_hook: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    tone: Mapped[ProposalTone] = mapped_column(
        Enum(ProposalTone, name="proposal_tone_enum"),
        default=ProposalTone.PROFESSIONAL,
        nullable=False,
    )

    status: Mapped[ProposalStatus] = mapped_column(
        Enum(ProposalStatus, name="proposal_status_enum"),
        default=ProposalStatus.GENERATED,
        nullable=False,
    )

    ai_model: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    prompt_version: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    generation_parameters: Mapped[dict | None] = mapped_column(
        # Store temperature, token limits and other settings.
        # Avoid storing API keys or secrets here.
        JSONB,
        nullable=True,
    )

    quality_score: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    user_notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    job: Mapped["Job"] = relationship()

    profile: Mapped["Profile"] = relationship()

    projects: Mapped[list["Project"]] = relationship(
        secondary=proposal_projects,
    )
