
"""create profile project matches

Revision ID: 7549378a0b56
Revises: 5499c5009562
Create Date: 2026-12-31 11:38:42.516032
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "7549378a0b56"
down_revision: Union[str, Sequence[str], None] = "5499c5009562"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create the new child table.
    op.create_table(
        "profile_project_matches",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            nullable=False,
        ),
        sa.Column(
            "profile_match_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("match_results.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "project_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column(
            "score_breakdown",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column(
            "matched_requirements",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "missing_requirements",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    op.create_index(
        "ix_profile_project_matches_profile_match_id",
        "profile_project_matches",
        ["profile_match_id"],
    )
    op.create_index(
        "ix_profile_project_matches_project_id",
        "profile_project_matches",
        ["project_id"],
    )

    # 2. Copy existing JSONB project matches into the new table.
    op.execute("""
        INSERT INTO profile_project_matches (
            id,
            profile_match_id,
            project_id,
            score,
            rank,
            score_breakdown,
            explanation,
            matched_requirements,
            missing_requirements
        )
        SELECT
            gen_random_uuid(),
            m.id,
            (p.item->>'project_id')::uuid,
            COALESCE((p.item->>'score')::double precision, 0),
            COALESCE((p.item->>'rank')::integer, 1),
            COALESCE(p.item->'score_breakdown', '{}'::jsonb),
            p.item->>'explanation',
            COALESCE(p.item->'matched_requirements', '[]'::jsonb),
            COALESCE(p.item->'missing_requirements', '[]'::jsonb)
        FROM match_results AS m
        CROSS JOIN LATERAL
            jsonb_array_elements(
                CASE
                    WHEN jsonb_typeof(m.matching_projects) = 'array'
                    THEN m.matching_projects
                    ELSE '[]'::jsonb
                END
            ) AS p(item)
        WHERE p.item ? 'project_id';
    """)

    # 3. Remove the old JSONB column after copying its data.
    op.drop_column("match_results", "matching_projects")


def downgrade() -> None:
    # 1. Restore the old JSONB column.
    op.add_column(
        "match_results",
        sa.Column(
            "matching_projects",
            postgresql.JSONB(),
            nullable=True,
        ),
    )

    # 2. Reconstruct the JSONB arrays from the child table.
    op.execute("""
        UPDATE match_results AS m
        SET matching_projects = (
            SELECT jsonb_agg(
                jsonb_build_object(
                    'project_id', ppm.project_id,
                    'score', ppm.score,
                    'rank', ppm.rank,
                    'score_breakdown', ppm.score_breakdown,
                    'explanation', ppm.explanation,
                    'matched_requirements', ppm.matched_requirements,
                    'missing_requirements', ppm.missing_requirements
                )
                ORDER BY ppm.rank
            )
            FROM profile_project_matches AS ppm
            WHERE ppm.profile_match_id = m.id
        )
        WHERE EXISTS (
            SELECT 1
            FROM profile_project_matches AS ppm
            WHERE ppm.profile_match_id = m.id
        );
    """)

    # 3. Drop the new table and indexes.
    op.drop_index(
        "ix_profile_project_matches_project_id",
        table_name="profile_project_matches",
    )
    op.drop_index(
        "ix_profile_project_matches_profile_match_id",
        table_name="profile_project_matches",
    )
    op.drop_table("profile_project_matches")
