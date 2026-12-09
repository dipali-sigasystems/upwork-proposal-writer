
import uuid
from datetime import datetime

from sqlalchemy import Text, Integer, Numeric, DateTime, text
from sqlalchemy.dialects.postgresql import UUID, ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from pgvector.sqlalchemy import Vector

from app.core.database import Base


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()")
    )

    name: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)

    hourly_rate: Mapped[float] = mapped_column(
        Numeric, default=0, server_default=text("0")
    )

    bio: Mapped[str] = mapped_column(Text, nullable=False)

    skills: Mapped[list] = mapped_column(
        ARRAY(Text), default=list, server_default=text("'{}'")
    )

    experience_summary: Mapped[str] = mapped_column(
        Text, default="", server_default=text("''")
    )

    portfolio_items: Mapped[list] = mapped_column(
        JSONB, default=list, server_default=text("'[]'::jsonb")
    )

    past_proposals: Mapped[list] = mapped_column(
        JSONB, default=list, server_default=text("'[]'::jsonb")
    )

    location: Mapped[str] = mapped_column(
        Text, default="", server_default=text("''")
    )
    agency: Mapped[str] = mapped_column(
        Text, default="", server_default=text("''")
    )
    job_success_score: Mapped[str] = mapped_column(
        Text, default="", server_default=text("''")
    )
    total_earnings: Mapped[str] = mapped_column(
        Text, default="", server_default=text("''")
    )
    total_jobs: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )
    total_hours: Mapped[str] = mapped_column(
        Text, default="", server_default=text("''")
    )
    availability: Mapped[str] = mapped_column(
        Text, default="", server_default=text("''")
    )
    availability_status: Mapped[str] = mapped_column(
        Text, default="available", server_default=text("'available'")
    )
    specialized_role: Mapped[str] = mapped_column(
        Text, default="", server_default=text("''")
    )
    response_time: Mapped[str] = mapped_column(
        Text, default="", server_default=text("''")
    )

    languages: Mapped[list] = mapped_column(
        ARRAY(Text), default=list, server_default=text("'{}'")
    )
    working_style: Mapped[list] = mapped_column(
        ARRAY(Text), default=list, server_default=text("'{}'")
    )
    badges: Mapped[list] = mapped_column(
        ARRAY(Text), default=list, server_default=text("'{}'")
    )

    education: Mapped[list] = mapped_column(
        JSONB, default=list, server_default=text("'[]'::jsonb")
    )
    certifications: Mapped[list] = mapped_column(
        JSONB, default=list, server_default=text("'[]'::jsonb")
    )
    work_history: Mapped[list] = mapped_column(
        JSONB, default=list, server_default=text("'[]'::jsonb")
    )
    employment_history: Mapped[list] = mapped_column(
        JSONB, default=list, server_default=text("'[]'::jsonb")
    )
    testimonials: Mapped[list] = mapped_column(
        JSONB, default=list, server_default=text("'[]'::jsonb")
    )

    embedding: Mapped[list | None] = mapped_column(
        Vector(384), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=text("now()"),
        onupdate=text("now()")
    )
