from datetime import UTC, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.mysql import DATETIME, LONGTEXT
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utc_now() -> datetime:
    # MySQL DATETIME columns store UTC without a timezone suffix.
    return datetime.now(UTC).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class Record:
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=utc_now)


class MutableRecord(Record):
    updated_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=utc_now, onupdate=utc_now)


class User(MutableRecord, Base):
    __tablename__ = 'users'
    username: Mapped[str] = mapped_column(String(32))
    username_key: Mapped[str] = mapped_column(String(128), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))


class LoginSession(Record, Base):
    __tablename__ = 'login_sessions'
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    credential_digest: Mapped[str] = mapped_column(String(128), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), index=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=6))


class Conversation(MutableRecord, Base):
    __tablename__ = 'conversations'
    __table_args__ = (
        UniqueConstraint('user_id', 'creation_key', name='uq_conversation_creation'),
        Index('ix_conversation_activity', 'user_id', 'last_activity_at', 'id'),
    )
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    creation_key: Mapped[str] = mapped_column(String(36))
    title: Mapped[str] = mapped_column(String(50), default='新对话')
    title_manual: Mapped[bool] = mapped_column(Boolean, default=False)
    last_activity_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=utc_now)


class Message(MutableRecord, Base):
    __tablename__ = 'messages'
    __table_args__ = (
        UniqueConstraint('conversation_id', 'turn_no', 'attempt_no', name='uq_message_version'),
        UniqueConstraint('conversation_id', 'request_id', name='uq_message_request'),
        Index('ix_message_status', 'status', 'updated_at'),
    )
    conversation_id: Mapped[int] = mapped_column(ForeignKey('conversations.id'))
    turn_no: Mapped[int] = mapped_column(Integer)
    attempt_no: Mapped[int] = mapped_column(Integer)
    role: Mapped[str] = mapped_column(String(16))
    content: Mapped[str] = mapped_column(LONGTEXT, default='')
    status: Mapped[str] = mapped_column(String(16))
    request_id: Mapped[str | None] = mapped_column(String(36))
    model_key: Mapped[str | None] = mapped_column(String(32))
    thinking_enabled: Mapped[bool | None] = mapped_column(Boolean)
    search_enabled: Mapped[bool | None] = mapped_column(Boolean)
    search_status: Mapped[str | None] = mapped_column(String(16))
    summary: Mapped[str | None] = mapped_column(Text)
    error_code: Mapped[str | None] = mapped_column(String(64))
    finished_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=6))


class SearchReference(Record, Base):
    __tablename__ = 'search_references'
    __table_args__ = (UniqueConstraint('message_id', 'position', name='uq_reference_position'),)
    message_id: Mapped[int] = mapped_column(ForeignKey('messages.id'))
    position: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(512))
    url: Mapped[str] = mapped_column(Text)
    snippet: Mapped[str | None] = mapped_column(Text)
