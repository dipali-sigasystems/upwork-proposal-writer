"""Remove obsolete project columns."""

from alembic import op


revision = "YOUR_NEW_REVISION_ID"
down_revision = "d29d16b69837"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("projects", "description")
    op.drop_column("projects", "industry")
    op.drop_column("projects", "project_type")
    op.drop_column("projects", "problem_statement")
    op.drop_column("projects", "solution")
    op.drop_column("projects", "responsibilities")
    op.drop_column("projects", "outcomes")
    op.drop_column("projects", "tech_stack")
    op.drop_column("projects", "project_url")
    op.drop_column("projects", "images")
    op.drop_column("projects", "additional_information")
    op.drop_column("projects", "embedding")
    op.drop_column("projects", "status")
    op.drop_column("projects", "is_active")


def downgrade() -> None:
    pass