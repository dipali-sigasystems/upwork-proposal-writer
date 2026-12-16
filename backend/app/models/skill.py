
from typing import TYPE_CHECKING

from sqlalchemy import String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.profile import Profile
    from app.models.portfolio import Project


class Skill(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Represents a reusable technical or professional skill."""

    __tablename__ = "skills"

    __table_args__ = (
        UniqueConstraint("name", name="uq_skills_name"),
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    category: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    profiles: Mapped[list["Profile"]] = relationship(
        secondary="profile_skills",
        back_populates="skills",
    )

    projects: Mapped[list["Project"]] = relationship(
        secondary="project_skills",
        back_populates="skills",
    )
