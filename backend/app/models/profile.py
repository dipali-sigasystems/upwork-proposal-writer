
from decimal import Decimal
from typing import TYPE_CHECKING

from pgvector.sqlalchemy import Vector

from sqlalchemy import (
    Boolean,
    Column,
    Enum,
    ForeignKey,
    Numeric,
    String,
    Table,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import (
    Base,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)
from app.models.enums import ExperienceLevel


if TYPE_CHECKING:
    from app.models.project import Project
    from app.models.skill import Skill


# ---------------------------------------------------------
# Profile Skills Association Table
# ---------------------------------------------------------

profile_skills = Table(
    "profile_skills",
    Base.metadata,
    Column(
        "profile_id",
        ForeignKey("profiles.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "skill_id",
        ForeignKey("skills.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


# ---------------------------------------------------------
# Profile Model
# ---------------------------------------------------------

class Profile(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    Base,
):
    """Represents an Upwork freelancer profile."""

    __tablename__ = "profiles"

    # -----------------------------------------------------
    # Basic Information
    # -----------------------------------------------------

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    title: Mapped[str] = mapped_column(
        String(250),
        nullable=False,
    )

    overview: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    profile_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    # -----------------------------------------------------
    # Professional Information
    # -----------------------------------------------------

    hourly_rate: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2),
        nullable=True,
    )

    experience_level: Mapped[ExperienceLevel | None] = mapped_column(
        Enum(
            ExperienceLevel,
            name="experience_level_enum",
        ),
        nullable=True,
    )

    category: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    specialized_profile: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    # -----------------------------------------------------
    # Upwork Performance Information
    # -----------------------------------------------------

    location: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    availability_status: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    job_success_score: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2),
        nullable=True,
    )

    total_earnings: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2),
        nullable=True,
    )

    total_jobs: Mapped[int] = mapped_column(
        default=0,
        nullable=False,
    )

    total_hours: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )

    currency: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="USD",
    )

    # -----------------------------------------------------
    # Additional Information
    # -----------------------------------------------------

    additional_information: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    # -----------------------------------------------------
    # Embedding
    # -----------------------------------------------------

    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(384),
        nullable=True,
    )

    # -----------------------------------------------------
    # Status
    # -----------------------------------------------------

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    # -----------------------------------------------------
    # Relationships
    # -----------------------------------------------------

    projects: Mapped[list["Project"]] = relationship(
        back_populates="profile",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    skills: Mapped[list["Skill"]] = relationship(
        secondary=profile_skills,
        back_populates="profiles",
    )
