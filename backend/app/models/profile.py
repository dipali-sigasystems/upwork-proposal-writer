
import uuid
from datetime import datetime

from sqlalchemy import String, Text, Integer, Float, DateTime, text
from sqlalchemy.dialects.postgresql import UUID, ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from pgvector.sqlalchemy import Vector

from app.core.database import Base


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    name: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    hourly_rate: Mapped[float] = mapped_column(Float, default=0)
    bio: Mapped[str] = mapped_column(Text, nullable=False)

    skills: Mapped[list] = mapped_column(
        ARRAY(Text), default=list
    )

    experience_summary: Mapped[str] = mapped_column(
        Text, default=""
    )

    portfolio_items: Mapped[dict] = mapped_column(
        JSONB, default=list
    )
    past_proposals: Mapped[dict] = mapped_column(
        JSONB, default=list
    )

    location: Mapped[str] = mapped_column(Text, default="")
    agency: Mapped[str] = mapped_column(Text, default="")
    job_success_score: Mapped[str] = mapped_column(Text, default="")
    total_earnings: Mapped[str] = mapped_column(Text, default="")
    total_jobs: Mapped[int] = mapped_column(Integer, default=0)
    total_hours: Mapped[str] = mapped_column(Text, default="")
    availability: Mapped[str] = mapped_column(Text, default="")
    availability_status: Mapped[str] = mapped_column(
        Text, default="available"
    )
    specialized_role: Mapped[str] = mapped_column(Text, default="")
    response_time: Mapped[str] = mapped_column(Text, default="")

    languages: Mapped[list] = mapped_column(
        ARRAY(Text), default=list
    )
    working_style: Mapped[list] = mapped_column(
        ARRAY(Text), default=list
    )
    badges: Mapped[list] = mapped_column(
        ARRAY(Text), default=list
    )

    education: Mapped[dict] = mapped_column(JSONB, default=list)
    certifications: Mapped[dict] = mapped_column(JSONB, default=list)
    work_history: Mapped[dict] = mapped_column(JSONB, default=list)
    employment_history: Mapped[dict] = mapped_column(JSONB, default=list)
    testimonials: Mapped[dict] = mapped_column(JSONB, default=list)

    embedding: Mapped[list | None] = mapped_column(
        Vector(384), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
