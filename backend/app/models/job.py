
# import uuid
# from datetime import datetime

# from sqlalchemy import Text, DateTime, ARRAY, text
# from sqlalchemy.dialects.postgresql import UUID
# from sqlalchemy.orm import Mapped, mapped_column

# from app.core.database import Base


# class Job(Base):
#     __tablename__ = "jobs"

#     id: Mapped[uuid.UUID] = mapped_column(
#         UUID(as_uuid=True),
#         primary_key=True,
#         default=uuid.uuid4,
#         server_default=text("gen_random_uuid()")
#     )

#     title: Mapped[str] = mapped_column(Text, nullable=False)

#     description: Mapped[str] = mapped_column(Text, nullable=False)

#     required_skills: Mapped[list] = mapped_column(
#         ARRAY(Text),
#         default=list,
#         server_default=text("'{}'")
#     )

#     budget_or_rate: Mapped[str | None] = mapped_column(
#         Text,
#         nullable=True
#     )

#     created_at: Mapped[datetime] = mapped_column(
#         DateTime(timezone=True),
#         server_default=text("now()")
#     )

#     updated_at: Mapped[datetime] = mapped_column(
#         DateTime(timezone=True),
#         server_default=text("now()"),
#         onupdate=text("now()")
#     )



from pgvector.sqlalchemy import Vector
from sqlalchemy import Enum, Float, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.matching import MatchResult
    from app.models.proposal import Proposal

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import ExperienceLevel, JobStatus


class Job(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Represents an Upwork job description."""

    __tablename__ = "jobs"

    title: Mapped[str] = mapped_column(
        String(300),
        nullable=False,
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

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

    experience_level: Mapped[ExperienceLevel | None] = mapped_column(
        Enum(ExperienceLevel, name="experience_level_enum"),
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

    extracted_requirements: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    analysis_summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(1536),
        nullable=True,
    )

    status: Mapped[JobStatus] = mapped_column(
        Enum(JobStatus, name="job_status_enum"),
        default=JobStatus.DRAFT,
        nullable=False,
    )

    analysis_model: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    analysis_prompt_version: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )
matches: Mapped[list["MatchResult"]] = relationship(
    back_populates="job",
    cascade="all, delete-orphan",
)

proposals: Mapped[list["Proposal"]] = relationship(
    back_populates="job",
    cascade="all, delete-orphan",
)