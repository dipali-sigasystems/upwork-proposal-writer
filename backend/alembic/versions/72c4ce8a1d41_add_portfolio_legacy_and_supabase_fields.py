"""add portfolio legacy and supabase fields

Revision ID: 72c4ce8a1d41
Revises: 9024862a8995
Create Date: 2026-12-09 15:09:19.432818
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '72c4ce8a1d41'
down_revision: Union[str, Sequence[str], None] = '9024862a8995'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add original Supabase ID support
    op.add_column(
        'portfolio_projects',
        sa.Column('legacy_id', sa.Text(), nullable=True)
    )

    # Add original Supabase portfolio fields
    op.add_column(
        'portfolio_projects',
        sa.Column('client_industry', sa.Text(), nullable=True)
    )
    op.add_column(
        'portfolio_projects',
        sa.Column('problem_statement', sa.Text(), nullable=True)
    )
    op.add_column(
        'portfolio_projects',
        sa.Column('solution_delivered', sa.Text(), nullable=True)
    )
    op.add_column(
        'portfolio_projects',
        sa.Column('tech_stack', sa.ARRAY(sa.Text()), nullable=True)
    )
    op.add_column(
        'portfolio_projects',
        sa.Column('measurable_outcome', sa.Text(), nullable=True)
    )

    # Allow Supabase records without application-specific fields
    op.alter_column(
        'portfolio_projects',
        'role',
        existing_type=sa.Text(),
        nullable=True
    )
    op.alter_column(
        'portfolio_projects',
        'project_description',
        existing_type=sa.Text(),
        nullable=True
    )

    # Preserve original non-UUID IDs without allowing duplicates
    op.create_unique_constraint(
        'uq_portfolio_projects_legacy_id',
        'portfolio_projects',
        ['legacy_id']
    )


def downgrade() -> None:
    op.drop_constraint(
        'uq_portfolio_projects_legacy_id',
        'portfolio_projects',
        type_='unique'
    )

    op.alter_column(
        'portfolio_projects',
        'project_description',
        existing_type=sa.Text(),
        nullable=False
    )
    op.alter_column(
        'portfolio_projects',
        'role',
        existing_type=sa.Text(),
        nullable=False
    )

    op.drop_column('portfolio_projects', 'measurable_outcome')
    op.drop_column('portfolio_projects', 'tech_stack')
    op.drop_column('portfolio_projects', 'solution_delivered')
    op.drop_column('portfolio_projects', 'problem_statement')
    op.drop_column('portfolio_projects', 'client_industry')
    op.drop_column('portfolio_projects', 'legacy_id')