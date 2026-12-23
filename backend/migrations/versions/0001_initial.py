"""Initial MySQL schema. Keep this snapshot independent of future ORM changes."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision = '0001_initial'
down_revision = None
branch_labels = None
depends_on = None

TABLE_OPTIONS = {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4', 'mysql_collate': 'utf8mb4_bin'}


def common(*, mutable=False):
    columns = [
        sa.Column('id', sa.BigInteger(), primary_key=True),
        sa.Column('created_at', mysql.DATETIME(fsp=6), nullable=False),
    ]
    if mutable:
        columns.append(sa.Column('updated_at', mysql.DATETIME(fsp=6), nullable=False))
    return columns


def upgrade():
    op.create_table(
        'users', *common(mutable=True),
        sa.Column('username', sa.String(32), nullable=False),
        sa.Column('username_key', sa.String(128), nullable=False, unique=True),
        sa.Column('password_hash', sa.String(255), nullable=False),
        **TABLE_OPTIONS,
    )
    op.create_table(
        'login_sessions', *common(),
        sa.Column('user_id', sa.BigInteger(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('credential_digest', sa.String(128), nullable=False, unique=True),
        sa.Column('expires_at', mysql.DATETIME(fsp=6), nullable=False),
        sa.Column('revoked_at', mysql.DATETIME(fsp=6)),
        sa.Index('ix_login_sessions_user_id', 'user_id'),
        sa.Index('ix_login_sessions_expires_at', 'expires_at'),
        **TABLE_OPTIONS,
    )
    op.create_table(
        'conversations', *common(mutable=True),
        sa.Column('user_id', sa.BigInteger(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('creation_key', sa.String(36), nullable=False),
        sa.Column('title', sa.String(50), nullable=False),
        sa.Column('title_manual', sa.Boolean(), nullable=False),
        sa.Column('last_activity_at', mysql.DATETIME(fsp=6), nullable=False),
        sa.UniqueConstraint('user_id', 'creation_key', name='uq_conversation_creation'),
        sa.Index('ix_conversation_activity', 'user_id', 'last_activity_at', 'id'),
        **TABLE_OPTIONS,
    )
    op.create_table(
        'messages', *common(mutable=True),
        sa.Column('conversation_id', sa.BigInteger(), sa.ForeignKey('conversations.id'), nullable=False),
        sa.Column('turn_no', sa.Integer(), nullable=False),
        sa.Column('attempt_no', sa.Integer(), nullable=False),
        sa.Column('role', sa.String(16), nullable=False),
        sa.Column('content', mysql.LONGTEXT(), nullable=False),
        sa.Column('status', sa.String(16), nullable=False),
        sa.Column('request_id', sa.String(36)),
        sa.Column('model_key', sa.String(32)),
        sa.Column('thinking_enabled', sa.Boolean()),
        sa.Column('search_enabled', sa.Boolean()),
        sa.Column('search_status', sa.String(16)),
        sa.Column('summary', sa.Text()),
        sa.Column('error_code', sa.String(64)),
        sa.Column('finished_at', mysql.DATETIME(fsp=6)),
        sa.UniqueConstraint('conversation_id', 'turn_no', 'attempt_no', name='uq_message_version'),
        sa.UniqueConstraint('conversation_id', 'request_id', name='uq_message_request'),
        sa.Index('ix_message_status', 'status', 'updated_at'),
        **TABLE_OPTIONS,
    )
    op.create_table(
        'search_references', *common(),
        sa.Column('message_id', sa.BigInteger(), sa.ForeignKey('messages.id'), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(512), nullable=False),
        sa.Column('url', sa.Text(), nullable=False),
        sa.Column('snippet', sa.Text()),
        sa.UniqueConstraint('message_id', 'position', name='uq_reference_position'),
        **TABLE_OPTIONS,
    )


def downgrade():
    from app.config import require_test_database

    if op.get_context().as_sql:
        raise ValueError('Cannot verify the target database for an offline downgrade')
    require_test_database(op.get_bind().engine.url)
    for name in ('search_references', 'messages', 'conversations', 'login_sessions', 'users'):
        op.drop_table(name)
