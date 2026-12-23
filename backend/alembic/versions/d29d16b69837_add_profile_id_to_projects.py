"""Add profile_id to projects."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "d29d16b69837"
down_revision = "ffceb897ad10"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "projects",
        sa.Column(
            "profile_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
    )

    op.create_foreign_key(
        "fk_projects_profile_id_profiles",
        "projects",
        "profiles",
        ["profile_id"],
        ["id"],
        ondelete="CASCADE",
    )

    op.create_index(
        "ix_projects_profile_id",
        "projects",
        ["profile_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_projects_profile_id", table_name="projects")

    op.drop_constraint(
        "fk_projects_profile_id_profiles",
        "projects",
        type_="foreignkey",
    )

    op.drop_column("projects", "profile_id")