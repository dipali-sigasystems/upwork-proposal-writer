
"""add currency to profiles

Revision ID: ffceb897ad10
Revises: 7b48d6db98ab
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'ffceb897ad10'
down_revision: Union[str, Sequence[str], None] = '7b48d6db98ab'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'profiles',
        sa.Column(
            'currency',
            sa.String(length=10),
            nullable=False,
            server_default='USD'
        )
    )

    # Remove the database-level default after existing rows
    # have received USD.
    op.alter_column(
        'profiles',
        'currency',
        server_default=None
    )


def downgrade() -> None:
    op.drop_column('profiles', 'currency')
