"""baseline: extensions

Revision ID: 0001
Revises:
Create Date: 2026-12-20
"""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # citext is used for case-insensitive e-mail addresses (Phase 1). Idempotent.
    op.execute("CREATE EXTENSION IF NOT EXISTS citext")


def downgrade() -> None:
    op.execute("DROP EXTENSION IF EXISTS citext")
