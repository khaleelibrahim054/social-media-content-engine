"""jobs: index dedupe_key (any-status lookup) and created_at (Jobs screen sort)

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-20
"""

from alembic import op

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index('ix_jobs_dedupe_key', 'jobs', ['dedupe_key'], unique=False, if_not_exists=True)
    op.create_index('ix_jobs_created_at', 'jobs', ['created_at'], unique=False, if_not_exists=True)


def downgrade() -> None:
    op.drop_index('ix_jobs_created_at', table_name='jobs', if_exists=True)
    op.drop_index('ix_jobs_dedupe_key', table_name='jobs', if_exists=True)
