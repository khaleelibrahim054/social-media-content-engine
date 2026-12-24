"""reel_versions.check_problems: problems the frame check found (shown with the approval request)

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-24
"""

from alembic import op

revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE reel_versions ADD COLUMN IF NOT EXISTS check_problems JSONB NOT NULL DEFAULT '[]'::jsonb")
    op.alter_column('reel_versions', 'check_problems', server_default=None)


def downgrade() -> None:
    op.execute("ALTER TABLE reel_versions DROP COLUMN IF EXISTS check_problems")
