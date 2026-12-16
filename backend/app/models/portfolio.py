
# import uuid
# from typing import TYPE_CHECKING

# from pgvector.sqlalchemy import Vector
# from sqlalchemy import (
#     Boolean,
#     Column,
#     ForeignKey,
#     String,
#     Table,
#     Text,
#     Enum,
# )
# from sqlalchemy.dialects.postgresql import JSONB
# from sqlalchemy.orm import Mapped, mapped_column, relationship

# from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
# from app.models.enums import ProjectStatus

# if TYPE_CHECKING:
#     from app.models.profile import Profile
#     from app.models.skill import Skill


# profile_projects = Table(
#     "profile_projects",
#     Base.metadata,
#     Column(
#         "profile_id",
#         ForeignKey("profiles.id", ondelete="CASCADE"),
#         primary_key=True,
#     ),
#     Column(
#         "project_id",
#         ForeignKey("projects.id", ondelete="CASCADE"),
#         primary_key=True,
#     ),
# )


# project_skills = Table(
#     "project_skills",
#     Base.metadata,
#     Column(
#         "project_id",
#         ForeignKey("projects.id", ondelete="CASCADE"),
#         primary_key=True,
#     ),
#     Column(
#         "skill_id",
#         ForeignKey("skills.id", ondelete="CASCADE"),
#         primary_key=True,
#     ),
# )


# class Project(UUIDPrimaryKeyMixin, TimestampMixin, Base):
#     """Represents an individual portfolio project."""

#     __tablename__ = "projects"

#     title: Mapped[str] = mapped_column(
#         String(200),
#         nullable=False,
#     )

#     description: Mapped[str] = mapped_column(
#         Text,
#         nullable=False,
#     )

#     industry: Mapped[str | None] = mapped_column(
#         String(150),
#         nullable=True,
#     )

#     project_type: Mapped[str | None] = mapped_column(
#         String(150),
#         nullable=True,
#     )

#     problem_statement: Mapped[str | None] = mapped_column(
#         Text,
#         nullable=True,
#     )

#     solution: Mapped[str | None] = mapped_column(
#         Text,
#         nullable=True,
#     )

#     responsibilities: Mapped[str | None] = mapped_column(
#         Text,
#         nullable=True,
#     )

#     outcomes: Mapped[str | None] = mapped_column(
#         Text,
#         nullable=True,
#     )

#     tech_stack: Mapped[list[str]] = mapped_column(
#         JSONB,
#         default=list,
#         nullable=False,
#     )

#     project_url: Mapped[str | None] = mapped_column(
#         String(500),
#         nullable=True,
#     )

#     images: Mapped[list[dict]] = mapped_column(
#         JSONB,
#         default=list,
#         nullable=False,
#     )

#     additional_information: Mapped[dict | None] = mapped_column(
#         JSONB,
#         nullable=True,
#     )

#     embedding: Mapped[list[float] | None] = mapped_column(
#         Vector(1536),
#         nullable=True,
#     )

#     status: Mapped[ProjectStatus] = mapped_column(
#         Enum(ProjectStatus, name="project_status_enum"),
#         default=ProjectStatus.DRAFT,
#         nullable=False,
#     )

#     is_active: Mapped[bool] = mapped_column(
#         Boolean,
#         default=True,
#         nullable=False,
#     )

#     profiles: Mapped[list["Profile"]] = relationship(
#         secondary=profile_projects,
#         back_populates="projects",
#     )

#     skills: Mapped[list["Skill"]] = relationship(
#         secondary=project_skills,
#         back_populates="projects",
#     )



import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    String,
    Text,
    ForeignKey,
    Table,
    Column,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.profile import Profile
    from app.models.skill import Skill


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


class Project(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Represents a portfolio project belonging to one profile."""

    __tablename__ = "projects"

    profile_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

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

    skills: Mapped[list["Skill"]] = relationship(
        secondary=project_skills,
        back_populates="projects",
    )

    live_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    profile: Mapped["Profile"] = relationship(
        back_populates="projects",
    )
