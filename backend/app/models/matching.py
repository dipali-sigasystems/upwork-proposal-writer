
from uuid import UUID
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Enum,
    Float,
    ForeignKey,
    Integer,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import (
    Base,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)
from app.models.enums import MatchFeedback, MatchType


if TYPE_CHECKING:
    from app.models.job import Job
    from app.models.profile import Profile
    from app.models.project import Project


class MatchResult(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Stores profile and portfolio project matching results."""

    __tablename__ = "match_results"

    __table_args__ = (
        CheckConstraint(
            """
            (
                match_type = 'profile'
                AND profile_id IS NOT NULL
                AND project_id IS NULL
            )
            OR
            (
                match_type = 'project'
                AND project_id IS NOT NULL
                AND profile_id IS NULL
            )
            """,
            name="ck_match_result_target",
        ),
    )

    # Job associated with this matching result
    job_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Type of matching: profile or project
    match_type: Mapped[MatchType] = mapped_column(
        Enum(
            MatchType,
            name="match_type_enum",
            values_callable=lambda enum_cls: [
                member.value for member in enum_cls
            ],
        ),
        nullable=False,
    )

    # Profile ID for profile-level matching
    profile_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    # Project ID for project-level matching
    project_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    # Matching score
    score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    # Position in matching results
    rank: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    # Detailed matching score information
    score_breakdown: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )

    # Explanation of the matching result
    explanation: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # Requirements satisfied by the profile or project
    matched_requirements: Mapped[list[str]] = mapped_column(
        JSONB,
        default=list,
        nullable=False,
    )

    # Requirements not satisfied
    missing_requirements: Mapped[list[str]] = mapped_column(
        JSONB,
        default=list,
        nullable=False,
    )

    # User feedback about the matching result
    feedback: Mapped[MatchFeedback | None] = mapped_column(
        Enum(
            MatchFeedback,
            name="match_feedback_enum",
            values_callable=lambda enum_cls: [
                member.value for member in enum_cls
            ],
        ),
        nullable=True,
    )

    # Relationships
    job: Mapped["Job"] = relationship(
        back_populates="matches",
    )

    profile: Mapped["Profile | None"] = relationship()

    project: Mapped["Project | None"] = relationship()
