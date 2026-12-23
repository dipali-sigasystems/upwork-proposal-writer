"""Standardize embedding dimensions to 384."""

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector


revision = "3bde86d6f2b1"
down_revision = "9c74581c3c21"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Change profile embeddings from vector(1536) to vector(384).
    op.alter_column(
        "profiles",
        "embedding",
        existing_type=Vector(1536),
        type_=Vector(384),
        existing_nullable=True,
        postgresql_using="embedding::vector(384)",
    )

    # Change job embeddings from vector(1536) to vector(384).
    op.alter_column(
        "jobs",
        "embedding",
        existing_type=Vector(1536),
        type_=Vector(384),
        existing_nullable=True,
        postgresql_using="embedding::vector(384)",
    )

    # Add project embeddings.
    op.add_column(
        "projects",
        sa.Column(
            "embedding",
            Vector(384),
            nullable=True,
        ),
    )


def downgrade() -> None:
    # Existing 384-dimensional embeddings cannot be expanded
    # into valid 1536-dimensional embeddings.
    # Clear them before restoring the previous dimensions.
    op.execute("UPDATE profiles SET embedding = NULL")
    op.execute("UPDATE jobs SET embedding = NULL")

    op.drop_column("projects", "embedding")

    op.alter_column(
        "profiles",
        "embedding",
        existing_type=Vector(384),
        type_=Vector(1536),
        existing_nullable=True,
        postgresql_using="embedding::vector(1536)",
    )

    op.alter_column(
        "jobs",
        "embedding",
        existing_type=Vector(384),
        type_=Vector(1536),
        existing_nullable=True,
        postgresql_using="embedding::vector(1536)",
    )