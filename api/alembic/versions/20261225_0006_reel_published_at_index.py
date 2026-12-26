"""reels (page_id, published_at): the metrics screens filter published reels by page and date

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-25
"""

from alembic import op

revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE INDEX IF NOT EXISTS ix_reels_page_id_published_at ON reels (page_id, published_at)")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_reels_page_id_published_at")
