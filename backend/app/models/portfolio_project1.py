
# import uuid
# from datetime import datetime
# from typing import Optional

# from sqlalchemy import Text, DateTime, ForeignKey, ARRAY, text
# from sqlalchemy.dialects.postgresql import UUID
# from sqlalchemy.orm import Mapped, mapped_column

# from pgvector.sqlalchemy import Vector

# from app.models.base import Base


# class PortfolioProject(Base):
#     __tablename__ = "portfolio_projects"

#     id: Mapped[uuid.UUID] = mapped_column(
#         UUID(as_uuid=True),
#         primary_key=True,
#         default=uuid.uuid4,
#         server_default=text("gen_random_uuid()")
#     )

#     # Stores the original non-UUID ID when one exists.
#     legacy_id: Mapped[Optional[str]] = mapped_column(
#         Text,
#         unique=True,
#         nullable=True
#     )
#     profile_id: Mapped[uuid.UUID] = mapped_column(
#         UUID(as_uuid=True),
#         ForeignKey("profiles.id", ondelete="SET NULL"),
#         nullable=False
#     )

#     title: Mapped[str] = mapped_column(Text, nullable=False)

#     # Application portfolio fields
#     role: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
#     project_description: Mapped[Optional[str]] = mapped_column(
#         Text, nullable=True
#     )
#     skills: Mapped[list] = mapped_column(
#         ARRAY(Text),
#         default=list,
#         server_default=text("'{}'")
#     )
#     project_overview: Mapped[Optional[str]] = mapped_column(Text)
#     related_builds: Mapped[Optional[str]] = mapped_column(Text)

#     # Original Supabase portfolio fields
#     client_industry: Mapped[Optional[str]] = mapped_column(Text)
#     problem_statement: Mapped[Optional[str]] = mapped_column(Text)
#     solution_delivered: Mapped[Optional[str]] = mapped_column(Text)
#     tech_stack: Mapped[Optional[list]] = mapped_column(ARRAY(Text))
#     measurable_outcome: Mapped[Optional[str]] = mapped_column(Text)

#     live_url: Mapped[Optional[str]] = mapped_column(Text)

#     embedding: Mapped[Optional[list]] = mapped_column(
#         Vector(384),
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
