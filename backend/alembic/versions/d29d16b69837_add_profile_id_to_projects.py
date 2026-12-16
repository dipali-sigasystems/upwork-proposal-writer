
"""Add profile_id and new fields to projects."""

from alembic import op
import sqlalchemy as sa


revision = "d29d16b69837"
down_revision = "ffceb897ad10"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "projects",
        sa.Column("profile_id", sa.UUID(), nullable=False),
    )

    op.add_column(
        "projects",
        sa.Column("role", sa.String(length=150), nullable=False),
    )

    op.add_column(
        "projects",
        sa.Column("project_description", sa.Text(), nullable=False),
    )

    op.add_column(
        "projects",
        sa.Column("live_url", sa.String(length=500), nullable=True),
    )

    op.create_index(
        "ix_projects_profile_id",
        "projects",
        ["profile_id"],
        unique=False,
    )

    op.create_foreign_key(
        "fk_projects_profile_id_profiles",
        "projects",
        "profiles",
        ["profile_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_projects_profile_id_profiles",
        "projects",
        type_="foreignkey",
    )

    op.drop_index(
        "ix_projects_profile_id",
        table_name="projects",
    )

    op.drop_column("projects", "live_url")
    op.drop_column("projects", "project_description")
    op.drop_column("projects", "role")
    op.drop_column("projects", "profile_id")
