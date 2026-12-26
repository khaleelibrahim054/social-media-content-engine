"""Telegram bot: sent-message log, link codes, the plus_one_day approval action

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-24
"""

import sqlalchemy as sa
from alembic import op

revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None

OLD_ACTIONS = ('approve', 'changes', 'reschedule', 'drop', 'next_free_slot')
NEW_ACTIONS = (*OLD_ACTIONS, 'plus_one_day')


def _in(values: tuple[str, ...]) -> str:
    return ", ".join(f"'{v}'" for v in values)


def upgrade() -> None:
    op.execute("ALTER TABLE approval_tokens DROP CONSTRAINT IF EXISTS ck_approval_tokens_approval_action")
    op.execute(
        "ALTER TABLE approval_tokens ADD CONSTRAINT ck_approval_tokens_approval_action "
        f"CHECK (action IN ({_in(NEW_ACTIONS)}))"
    )
    op.create_table('telegram_messages',
    sa.Column('reel_id', sa.Uuid(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('chat_id', sa.BigInteger(), nullable=False),
    sa.Column('message_id', sa.BigInteger(), nullable=False),
    sa.Column('kind', sa.Enum('approval', 'reminder', 'changes_prompt', 'reschedule_menu', name='telegram_message_kind', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('buttons_cleared_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['reel_id'], ['reels.id'], name=op.f('fk_telegram_messages_reel_id_reels'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_telegram_messages')),
    sa.UniqueConstraint('chat_id', 'message_id', name=op.f('uq_telegram_messages_chat_id_message_id'))
    )
    op.create_index('ix_telegram_messages_reel_id_version', 'telegram_messages', ['reel_id', 'version'], unique=False)
    op.create_table('telegram_link_codes',
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('code_hash', sa.String(length=64), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_telegram_link_codes_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_telegram_link_codes')),
    sa.UniqueConstraint('code_hash', name=op.f('uq_telegram_link_codes_code_hash'))
    )
    op.create_index('ix_telegram_link_codes_user_id', 'telegram_link_codes', ['user_id'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_telegram_link_codes_user_id', table_name='telegram_link_codes')
    op.drop_table('telegram_link_codes')
    op.drop_index('ix_telegram_messages_reel_id_version', table_name='telegram_messages')
    op.drop_table('telegram_messages')
    op.execute("DELETE FROM approval_tokens WHERE action = 'plus_one_day'")
    op.execute("ALTER TABLE approval_tokens DROP CONSTRAINT IF EXISTS ck_approval_tokens_approval_action")
    op.execute(
        "ALTER TABLE approval_tokens ADD CONSTRAINT ck_approval_tokens_approval_action "
        f"CHECK (action IN ({_in(OLD_ACTIONS)}))"
    )
