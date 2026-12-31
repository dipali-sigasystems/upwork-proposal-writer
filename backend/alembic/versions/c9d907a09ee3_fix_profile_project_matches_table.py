
"""fix profile project matches table"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "NEW_REVISION_ID"
down_revision: Union[str, Sequence[str], None] = "7549378a0b56"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # Create table only if it does not exist.
    if not inspector.has_table("profile_project_matches"):
        op.create_table(
            "profile_project_matches",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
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

    # Preserve old JSONB data if the column still exists.
    inspector = sa.inspect(bind)
    match_columns = {
        column["name"]
        for column in inspector.get_columns("match_results")
    }

    if "matching_projects" in match_columns:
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
            CROSS JOIN LATERAL jsonb_array_elements(
                CASE
                    WHEN jsonb_typeof(m.matching_projects) = 'array'
                    THEN m.matching_projects
                    ELSE '[]'::jsonb
                END
            ) AS p(item)
            WHERE p.item ? 'project_id'
              AND m.matching_projects IS NOT NULL;
        """)

        op.drop_column("match_results", "matching_projects")


def downgrade() -> None:
    # Restore the old JSONB column.
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    match_columns = {
        column["name"]
        for column in inspector.get_columns("match_results")
    }

    if "matching_projects" not in match_columns:
        op.add_column(
            "match_results",
            sa.Column("matching_projects", postgresql.JSONB(), nullable=True),
        )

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

    if inspector.has_table("profile_project_matches"):
        op.drop_table("profile_project_matches")
