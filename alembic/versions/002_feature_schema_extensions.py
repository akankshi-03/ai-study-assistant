"""feature schema extensions

Revision ID: 002_feature_schema_extensions
Revises: 001_initial_schema
Create Date: 2026-04-21 00:30:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "002_feature_schema_extensions"
down_revision = "001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "quizzes",
        sa.Column(
            "questions_json",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )
    op.alter_column("quizzes", "questions_json", server_default=None)
    op.execute("ALTER TABLE summaries DROP CONSTRAINT IF EXISTS ck_summaries_summary_format")
    op.execute("ALTER TABLE summaries DROP CONSTRAINT IF EXISTS ck_summaries_summary_format_values")
    op.create_check_constraint(
        "ck_summaries_summary_format_values",
        "summaries",
        "format IN ('brief', 'detailed', 'bullet')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_summaries_summary_format_values", "summaries", type_="check")
    op.drop_column("quizzes", "questions_json")
