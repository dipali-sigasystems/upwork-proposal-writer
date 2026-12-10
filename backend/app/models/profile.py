
# import uuid
# from datetime import datetime

# from sqlalchemy import Text, Integer, Numeric, DateTime, text
# from sqlalchemy.dialects.postgresql import UUID, ARRAY, JSONB
# from sqlalchemy.orm import Mapped, mapped_column

# from pgvector.sqlalchemy import Vector

# from app.core.database import Base


# class Profile(Base):
#     __tablename__ = "profiles"

#     id: Mapped[uuid.UUID] = mapped_column(
#         UUID(as_uuid=True),
#         primary_key=True,
#         default=uuid.uuid4,
#         server_default=text("gen_random_uuid()")
#     )

#     name: Mapped[str] = mapped_column(Text, nullable=False)
#     title: Mapped[str] = mapped_column(Text, nullable=False)

#     hourly_rate: Mapped[float] = mapped_column(
#         Numeric, default=0, server_default=text("0")
#     )

#     bio: Mapped[str] = mapped_column(Text, nullable=False)

#     skills: Mapped[list] = mapped_column(
#         ARRAY(Text), default=list, server_default=text("'{}'")
#     )

#     experience_summary: Mapped[str] = mapped_column(
#         Text, default="", server_default=text("''")
#     )

#     portfolio_items: Mapped[list] = mapped_column(
#         JSONB, default=list, server_default=text("'[]'::jsonb")
#     )

#     past_proposals: Mapped[list] = mapped_column(
#         JSONB, default=list, server_default=text("'[]'::jsonb")
#     )

#     location: Mapped[str] = mapped_column(
#         Text, default="", server_default=text("''")
#     )
#     agency: Mapped[str] = mapped_column(
#         Text, default="", server_default=text("''")
#     )
#     job_success_score: Mapped[str] = mapped_column(
#         Text, default="", server_default=text("''")
#     )
#     total_earnings: Mapped[str] = mapped_column(
#         Text, default="", server_default=text("''")
#     )
#     total_jobs: Mapped[int] = mapped_column(
#         Integer, default=0, server_default=text("0")
#     )
#     total_hours: Mapped[str] = mapped_column(
#         Text, default="", server_default=text("''")
#     )
#     availability: Mapped[str] = mapped_column(
#         Text, default="", server_default=text("''")
#     )
#     availability_status: Mapped[str] = mapped_column(
#         Text, default="available", server_default=text("'available'")
#     )
#     specialized_role: Mapped[str] = mapped_column(
#         Text, default="", server_default=text("''")
#     )
#     response_time: Mapped[str] = mapped_column(
#         Text, default="", server_default=text("''")
#     )

#     languages: Mapped[list] = mapped_column(
#         ARRAY(Text), default=list, server_default=text("'{}'")
#     )
#     working_style: Mapped[list] = mapped_column(
#         ARRAY(Text), default=list, server_default=text("'{}'")
#     )
#     badges: Mapped[list] = mapped_column(
#         ARRAY(Text), default=list, server_default=text("'{}'")
#     )

#     education: Mapped[list] = mapped_column(
#         JSONB, default=list, server_default=text("'[]'::jsonb")
#     )
#     certifications: Mapped[list] = mapped_column(
#         JSONB, default=list, server_default=text("'[]'::jsonb")
#     )
#     work_history: Mapped[list] = mapped_column(
#         JSONB, default=list, server_default=text("'[]'::jsonb")
#     )
#     employment_history: Mapped[list] = mapped_column(
#         JSONB, default=list, server_default=text("'[]'::jsonb")
#     )
#     testimonials: Mapped[list] = mapped_column(
#         JSONB, default=list, server_default=text("'[]'::jsonb")
#     )

#     embedding: Mapped[list | None] = mapped_column(
#         Vector(384), nullable=True
#     )

#     created_at: Mapped[datetime] = mapped_column(
#         DateTime(timezone=True), server_default=text("now()")
#     )
#     updated_at: Mapped[datetime] = mapped_column(
#         DateTime(timezone=True),
#         server_default=text("now()"),
#         onupdate=text("now()")
#     )




import uuid
from typing import TYPE_CHECKING

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    Enum,
    Float,
    String,
    Text,
    Table,
    Column,
    ForeignKey,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import ExperienceLevel

if TYPE_CHECKING:
    from app.models.project import Project
    from app.models.skill import Skill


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


class Profile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Represents an Upwork freelancer profile."""

    __tablename__ = "profiles"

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

    hourly_rate: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    experience_level: Mapped[ExperienceLevel | None] = mapped_column(
        Enum(ExperienceLevel, name="experience_level_enum"),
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

    profile_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    additional_information: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(1536),
        nullable=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    projects: Mapped[list["Project"]] = relationship(
        secondary="profile_projects",
        back_populates="profiles",
    )

    skills: Mapped[list["Skill"]] = relationship(
        secondary=profile_skills,
        back_populates="profiles",
    )
