"""data model: every table of spec section 3, indexes, check constraints, audit_log append-only trigger

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-20
"""

from pathlib import Path

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

TRIGGERS_SQL = Path(__file__).resolve().parents[2] / "src" / "reels" / "db" / "triggers.sql"
STATEMENT_MARKER = "-- statement"

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('app_settings',
    sa.Column('key', sa.String(length=64), nullable=False),
    sa.Column('value', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_app_settings')),
    sa.UniqueConstraint('key', name=op.f('uq_app_settings_key'))
    )
    op.create_table('jobs',
    sa.Column('type', sa.Enum('PlanWeek', 'GenerateReel', 'RegenerateReel', 'NotifyApproval', 'SendReminder', 'PublishReel', 'CollectMetrics', 'RefreshIgToken', 'CleanupStorage', name='job_type', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('payload', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('status', sa.Enum('Queued', 'Running', 'Done', 'Failed', 'Dead', name='job_status', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('run_after', sa.DateTime(timezone=True), nullable=False),
    sa.Column('attempts', sa.Integer(), nullable=False),
    sa.Column('max_attempts', sa.Integer(), nullable=False),
    sa.Column('locked_by', sa.String(length=128), nullable=True),
    sa.Column('locked_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('last_error', sa.Text(), nullable=True),
    sa.Column('dedupe_key', sa.String(length=255), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint('attempts >= 0 AND max_attempts >= 1', name=op.f('ck_jobs_attempts_valid')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_jobs'))
    )
    op.create_index('ix_jobs_status_run_after', 'jobs', ['status', 'run_after'], unique=False)
    op.create_index('ix_jobs_type_status', 'jobs', ['type', 'status'], unique=False)
    op.create_index('uq_jobs_dedupe_key_active', 'jobs', ['dedupe_key'], unique=True, postgresql_where=sa.text("status IN ('Queued', 'Running') AND dedupe_key IS NOT NULL"))
    op.create_table('pages',
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('slug', sa.String(length=120), nullable=False),
    sa.Column('timezone', sa.String(length=64), nullable=False),
    sa.Column('profile', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('ig_user_id', sa.String(length=64), nullable=True),
    sa.Column('ig_access_token', sa.Text(), nullable=True),
    sa.Column('ig_token_expires_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('telegram_chat_id', sa.BigInteger(), nullable=True),
    sa.Column('active', sa.Boolean(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_pages')),
    sa.UniqueConstraint('slug', name=op.f('uq_pages_slug'))
    )
    op.create_index('ix_pages_active', 'pages', ['active'], unique=False)
    op.create_index('ix_pages_ig_token_expires_at', 'pages', ['ig_token_expires_at'], unique=False)
    op.create_table('roles',
    sa.Column('name', postgresql.CITEXT(), nullable=False),
    sa.Column('system_key', sa.String(length=32), nullable=True),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_roles'))
    )
    op.create_index('uq_roles_name_live', 'roles', ['name'], unique=True, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('uq_roles_system_key_live', 'roles', ['system_key'], unique=True, postgresql_where=sa.text('deleted_at IS NULL AND system_key IS NOT NULL'))
    op.create_table('scene_audio_cache',
    sa.Column('hash', sa.String(length=64), nullable=False),
    sa.Column('audio_key', sa.String(length=255), nullable=False),
    sa.Column('duration_sec', sa.Double(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_scene_audio_cache')),
    sa.UniqueConstraint('hash', name=op.f('uq_scene_audio_cache_hash'))
    )
    op.create_table('users',
    sa.Column('email', postgresql.CITEXT(), nullable=False),
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('password_hash', sa.String(length=255), nullable=True),
    sa.Column('status', sa.Enum('Invited', 'Active', 'Disabled', name='user_status', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('failed_logins', sa.Integer(), nullable=False),
    sa.Column('locked_until', sa.DateTime(timezone=True), nullable=True),
    sa.Column('telegram_user_id', sa.BigInteger(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint('failed_logins >= 0', name=op.f('ck_users_failed_logins_non_negative')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_users')),
    sa.UniqueConstraint('email', name=op.f('uq_users_email')),
    sa.UniqueConstraint('telegram_user_id', name=op.f('uq_users_telegram_user_id'))
    )
    op.create_index('ix_users_status', 'users', ['status'], unique=False)
    op.create_table('audit_log',
    sa.Column('actor_user_id', sa.Uuid(), nullable=True),
    sa.Column('actor_kind', sa.Enum('user', 'system', 'telegram', name='actor_kind', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('action', sa.String(length=64), nullable=False),
    sa.Column('entity_type', sa.String(length=64), nullable=True),
    sa.Column('entity_id', sa.Uuid(), nullable=True),
    sa.Column('data', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('reason', sa.Text(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['actor_user_id'], ['users.id'], name=op.f('fk_audit_log_actor_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_audit_log'))
    )
    op.create_index('ix_audit_log_action_created_at', 'audit_log', ['action', 'created_at'], unique=False)
    op.create_index('ix_audit_log_actor_user_id_created_at', 'audit_log', ['actor_user_id', 'created_at'], unique=False)
    op.create_index('ix_audit_log_created_at', 'audit_log', ['created_at'], unique=False)
    op.create_index('ix_audit_log_entity_type_entity_id', 'audit_log', ['entity_type', 'entity_id'], unique=False)
    op.create_table('password_reset_tokens',
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('token_hash', sa.String(length=64), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_password_reset_tokens_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_password_reset_tokens')),
    sa.UniqueConstraint('token_hash', name=op.f('uq_password_reset_tokens_token_hash'))
    )
    op.create_index('ix_password_reset_tokens_user_id', 'password_reset_tokens', ['user_id'], unique=False)
    op.create_table('plan_items',
    sa.Column('page_id', sa.Uuid(), nullable=False),
    sa.Column('title', sa.String(length=255), nullable=False),
    sa.Column('goal', sa.Text(), nullable=False),
    sa.Column('hook', sa.Text(), nullable=False),
    sa.Column('length_sec', sa.Integer(), nullable=False),
    sa.Column('topic', sa.String(length=255), nullable=False),
    sa.Column('scheduled_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('source', sa.Enum('Owner', 'Agent', name='plan_item_source', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('used', sa.Boolean(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint('length_sec BETWEEN 5 AND 90', name=op.f('ck_plan_items_length_sec_range')),
    sa.ForeignKeyConstraint(['page_id'], ['pages.id'], name=op.f('fk_plan_items_page_id_pages'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_plan_items'))
    )
    op.create_index('ix_plan_items_page_id_used_scheduled_at', 'plan_items', ['page_id', 'used', 'scheduled_at'], unique=False)
    op.create_index('ix_plan_items_scheduled_at', 'plan_items', ['scheduled_at'], unique=False)
    op.create_table('posting_slots',
    sa.Column('page_id', sa.Uuid(), nullable=False),
    sa.Column('weekday', sa.Integer(), nullable=False),
    sa.Column('local_time', sa.Time(), nullable=False),
    sa.Column('active', sa.Boolean(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint('weekday BETWEEN 0 AND 6', name=op.f('ck_posting_slots_weekday_range')),
    sa.ForeignKeyConstraint(['page_id'], ['pages.id'], name=op.f('fk_posting_slots_page_id_pages'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_posting_slots')),
    sa.UniqueConstraint('page_id', 'weekday', 'local_time', name='uq_posting_slots_page_id_weekday_local_time')
    )
    op.create_index('ix_posting_slots_page_id_active', 'posting_slots', ['page_id', 'active'], unique=False)
    op.create_table('role_permissions',
    sa.Column('role_id', sa.Uuid(), nullable=False),
    sa.Column('permission_key', sa.String(length=64), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['role_id'], ['roles.id'], name=op.f('fk_role_permissions_role_id_roles'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_role_permissions')),
    sa.UniqueConstraint('role_id', 'permission_key', name='uq_role_permissions_role_id_permission_key')
    )
    op.create_index('ix_role_permissions_role_id', 'role_permissions', ['role_id'], unique=False)
    op.create_table('sessions',
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('token_hash', sa.String(length=64), nullable=False),
    sa.Column('csrf_token', sa.String(length=128), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('last_seen_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('ip', sa.String(length=64), nullable=True),
    sa.Column('user_agent', sa.Text(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_sessions_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sessions')),
    sa.UniqueConstraint('token_hash', name=op.f('uq_sessions_token_hash'))
    )
    op.create_index('ix_sessions_expires_at', 'sessions', ['expires_at'], unique=False)
    op.create_index('ix_sessions_user_id', 'sessions', ['user_id'], unique=False)
    op.create_table('user_roles',
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('role_id', sa.Uuid(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['role_id'], ['roles.id'], name=op.f('fk_user_roles_role_id_roles'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_user_roles_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_user_roles')),
    sa.UniqueConstraint('user_id', 'role_id', name='uq_user_roles_user_id_role_id')
    )
    op.create_index('ix_user_roles_role_id', 'user_roles', ['role_id'], unique=False)
    op.create_index('ix_user_roles_user_id', 'user_roles', ['user_id'], unique=False)
    op.create_table('reels',
    sa.Column('page_id', sa.Uuid(), nullable=False),
    sa.Column('plan_item_id', sa.Uuid(), nullable=True),
    sa.Column('title', sa.String(length=255), nullable=False),
    sa.Column('brief', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('status', sa.Enum('PLANNED', 'GENERATING', 'AWAITING_APPROVAL', 'CHANGES_REQUESTED', 'REGENERATING', 'APPROVED', 'PUBLISHING', 'PUBLISHED', 'FAILED', 'DROPPED', name='reel_status', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('scheduled_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('current_version', sa.Integer(), nullable=False),
    sa.Column('approved_version', sa.Integer(), nullable=True),
    sa.Column('approved_by', sa.Uuid(), nullable=True),
    sa.Column('approved_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('reminder_sent_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('ig_container_id', sa.String(length=64), nullable=True),
    sa.Column('ig_media_id', sa.String(length=64), nullable=True),
    sa.Column('permalink', sa.Text(), nullable=True),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('publish_key', sa.String(length=80), nullable=True),
    sa.Column('last_error', sa.Text(), nullable=True),
    sa.Column('last_error_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint('approved_version IS NULL OR approved_version <= current_version', name=op.f('ck_reels_approved_version_not_ahead')),
    sa.CheckConstraint('current_version >= 0', name=op.f('ck_reels_current_version_non_negative')),
    sa.ForeignKeyConstraint(['approved_by'], ['users.id'], name=op.f('fk_reels_approved_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['page_id'], ['pages.id'], name=op.f('fk_reels_page_id_pages'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['plan_item_id'], ['plan_items.id'], name=op.f('fk_reels_plan_item_id_plan_items'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reels')),
    sa.UniqueConstraint('publish_key', name=op.f('uq_reels_publish_key'))
    )
    op.create_index('ix_reels_approved_by', 'reels', ['approved_by'], unique=False)
    op.create_index('ix_reels_page_id_scheduled_at', 'reels', ['page_id', 'scheduled_at'], unique=False)
    op.create_index('ix_reels_plan_item_id', 'reels', ['plan_item_id'], unique=False)
    op.create_index('ix_reels_status_scheduled_at', 'reels', ['status', 'scheduled_at'], unique=False)
    op.create_table('approval_tokens',
    sa.Column('token', sa.String(length=16), nullable=False),
    sa.Column('reel_id', sa.Uuid(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('action', sa.Enum('approve', 'changes', 'reschedule', 'drop', 'next_free_slot', name='approval_action', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['reel_id'], ['reels.id'], name=op.f('fk_approval_tokens_reel_id_reels'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_approval_tokens')),
    sa.UniqueConstraint('token', name=op.f('uq_approval_tokens_token'))
    )
    op.create_index('ix_approval_tokens_expires_at', 'approval_tokens', ['expires_at'], unique=False)
    op.create_index('ix_approval_tokens_reel_id_version', 'approval_tokens', ['reel_id', 'version'], unique=False)
    op.create_table('feedback',
    sa.Column('reel_id', sa.Uuid(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=True),
    sa.Column('source', sa.Enum('Telegram', 'Dashboard', name='feedback_source', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('comment', sa.Text(), nullable=False),
    sa.Column('applied_in_version', sa.Integer(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['reel_id'], ['reels.id'], name=op.f('fk_feedback_reel_id_reels'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_feedback_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_feedback'))
    )
    op.create_index('ix_feedback_reel_id_version', 'feedback', ['reel_id', 'version'], unique=False)
    op.create_index('ix_feedback_user_id', 'feedback', ['user_id'], unique=False)
    op.create_table('metric_snapshots',
    sa.Column('reel_id', sa.Uuid(), nullable=False),
    sa.Column('taken_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('views', sa.Integer(), nullable=False),
    sa.Column('reach', sa.Integer(), nullable=False),
    sa.Column('likes', sa.Integer(), nullable=False),
    sa.Column('comments', sa.Integer(), nullable=False),
    sa.Column('shares', sa.Integer(), nullable=False),
    sa.Column('saved', sa.Integer(), nullable=False),
    sa.Column('reels_skip_rate', sa.Double(), nullable=True),
    sa.Column('raw', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['reel_id'], ['reels.id'], name=op.f('fk_metric_snapshots_reel_id_reels'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_metric_snapshots'))
    )
    op.create_index('ix_metric_snapshots_reel_id_taken_at', 'metric_snapshots', ['reel_id', 'taken_at'], unique=False)
    op.create_table('reel_versions',
    sa.Column('reel_id', sa.Uuid(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('script', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('caption', sa.Text(), nullable=False),
    sa.Column('hashtags', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('durations', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('video_key', sa.String(length=255), nullable=True),
    sa.Column('preview_key', sa.String(length=255), nullable=True),
    sa.Column('thumbnail_key', sa.String(length=255), nullable=True),
    sa.Column('size_bytes', sa.BigInteger(), nullable=True),
    sa.Column('duration_sec', sa.Double(), nullable=True),
    sa.Column('changes_summary', sa.Text(), nullable=True),
    sa.Column('generation_log_key', sa.String(length=255), nullable=True),
    sa.Column('created_by', sa.Uuid(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint('version >= 1', name=op.f('ck_reel_versions_version_positive')),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_reel_versions_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['reel_id'], ['reels.id'], name=op.f('fk_reel_versions_reel_id_reels'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reel_versions')),
    sa.UniqueConstraint('reel_id', 'version', name='uq_reel_versions_reel_id_version')
    )
    op.create_index('ix_reel_versions_created_by', 'reel_versions', ['created_by'], unique=False)

    for statement in TRIGGERS_SQL.read_text(encoding="utf-8").split(STATEMENT_MARKER)[1:]:
        op.execute(statement.strip())


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS audit_log_append_only ON audit_log")
    op.execute("DROP FUNCTION IF EXISTS audit_log_reject_change()")
    op.drop_index('ix_reel_versions_created_by', table_name='reel_versions')
    op.drop_table('reel_versions')
    op.drop_index('ix_metric_snapshots_reel_id_taken_at', table_name='metric_snapshots')
    op.drop_table('metric_snapshots')
    op.drop_index('ix_feedback_user_id', table_name='feedback')
    op.drop_index('ix_feedback_reel_id_version', table_name='feedback')
    op.drop_table('feedback')
    op.drop_index('ix_approval_tokens_reel_id_version', table_name='approval_tokens')
    op.drop_index('ix_approval_tokens_expires_at', table_name='approval_tokens')
    op.drop_table('approval_tokens')
    op.drop_index('ix_reels_status_scheduled_at', table_name='reels')
    op.drop_index('ix_reels_plan_item_id', table_name='reels')
    op.drop_index('ix_reels_page_id_scheduled_at', table_name='reels')
    op.drop_index('ix_reels_approved_by', table_name='reels')
    op.drop_table('reels')
    op.drop_index('ix_user_roles_user_id', table_name='user_roles')
    op.drop_index('ix_user_roles_role_id', table_name='user_roles')
    op.drop_table('user_roles')
    op.drop_index('ix_sessions_user_id', table_name='sessions')
    op.drop_index('ix_sessions_expires_at', table_name='sessions')
    op.drop_table('sessions')
    op.drop_index('ix_role_permissions_role_id', table_name='role_permissions')
    op.drop_table('role_permissions')
    op.drop_index('ix_posting_slots_page_id_active', table_name='posting_slots')
    op.drop_table('posting_slots')
    op.drop_index('ix_plan_items_scheduled_at', table_name='plan_items')
    op.drop_index('ix_plan_items_page_id_used_scheduled_at', table_name='plan_items')
    op.drop_table('plan_items')
    op.drop_index('ix_password_reset_tokens_user_id', table_name='password_reset_tokens')
    op.drop_table('password_reset_tokens')
    op.drop_index('ix_audit_log_entity_type_entity_id', table_name='audit_log')
    op.drop_index('ix_audit_log_created_at', table_name='audit_log')
    op.drop_index('ix_audit_log_actor_user_id_created_at', table_name='audit_log')
    op.drop_index('ix_audit_log_action_created_at', table_name='audit_log')
    op.drop_table('audit_log')
    op.drop_index('ix_users_status', table_name='users')
    op.drop_table('users')
    op.drop_table('scene_audio_cache')
    op.drop_index('uq_roles_system_key_live', table_name='roles', postgresql_where=sa.text('deleted_at IS NULL AND system_key IS NOT NULL'))
    op.drop_index('uq_roles_name_live', table_name='roles', postgresql_where=sa.text('deleted_at IS NULL'))
    op.drop_table('roles')
    op.drop_index('ix_pages_ig_token_expires_at', table_name='pages')
    op.drop_index('ix_pages_active', table_name='pages')
    op.drop_table('pages')
    op.drop_index('uq_jobs_dedupe_key_active', table_name='jobs', postgresql_where=sa.text("status IN ('Queued', 'Running') AND dedupe_key IS NOT NULL"))
    op.drop_index('ix_jobs_type_status', table_name='jobs')
    op.drop_index('ix_jobs_status_run_after', table_name='jobs')
    op.drop_table('jobs')
    op.drop_table('app_settings')
