"""QA pass: indexes for filters and sorts that had none (published reels across pages, page + status + slot,
page history, feedback window, stale running jobs, jobs list by status)

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-26
"""

from alembic import op

revision = '0007'
down_revision = '0006'
branch_labels = None
depends_on = None

INDEXES = (
    ("ix_reels_status_published_at", "reels", "status, published_at"),
    ("ix_reels_page_id_status_scheduled_at", "reels", "page_id, status, scheduled_at"),
    ("ix_reels_page_id_created_at", "reels", "page_id, created_at"),
    ("ix_feedback_created_at", "feedback", "created_at"),
    ("ix_jobs_status_locked_at", "jobs", "status, locked_at"),
    ("ix_jobs_status_created_at", "jobs", "status, created_at"),
)


def upgrade() -> None:
    for name, table, columns in INDEXES:
        op.execute(f"CREATE INDEX IF NOT EXISTS {name} ON {table} ({columns})")


def downgrade() -> None:
    for name, _table, _columns in INDEXES:
        op.execute(f"DROP INDEX IF EXISTS {name}")
