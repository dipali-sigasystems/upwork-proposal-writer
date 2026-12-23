
import uuid
from typing import TYPE_CHECKING

from pgvector.sqlalchemy import Vector

from sqlalchemy import (
    Column,
    ForeignKey,
    String,
    Table,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import (
    Base,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)


if TYPE_CHECKING:
    from app.models.profile import Profile
    from app.models.skill import Skill


# ---------------------------------------------------------
# Project Skills Association Table
# ---------------------------------------------------------

project_skills = Table(
    "project_skills",
    Base.metadata,
    Column(
        "project_id",
        ForeignKey("projects.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "skill_id",
        ForeignKey("skills.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


# ---------------------------------------------------------
# Project Model
# ---------------------------------------------------------

class Project(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    Base,
):
    """Represents a portfolio project belonging to a profile."""

    __tablename__ = "projects"

    # -----------------------------------------------------
    # Profile Relationship
    # -----------------------------------------------------

    profile_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # -----------------------------------------------------
    # Project Information
    # -----------------------------------------------------

    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    role: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    project_description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    live_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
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

    profile: Mapped["Profile"] = relationship(
        back_populates="projects",
    )

    skills: Mapped[list["Skill"]] = relationship(
        secondary=project_skills,
        back_populates="projects",
    )
