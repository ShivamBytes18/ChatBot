import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import relationship

from database import Base


def utcnow():
    """Naive UTC timestamp (works on every Python version without deprecation warnings)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def new_id():
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=new_id)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=utcnow)

    chats = relationship("ChatSession", back_populates="user", cascade="all, delete-orphan")


class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(String(36), primary_key=True, default=new_id)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    title = Column(String(255), default="New Chat")
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="chats")
    messages = relationship(
        "Message",
        back_populates="chat",
        cascade="all, delete-orphan",
        order_by="Message.created_at",
    )


class Message(Base):
    __tablename__ = "messages"

    id = Column(String(36), primary_key=True, default=new_id)
    session_id = Column(String(36), ForeignKey("chat_sessions.id"), nullable=False)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utcnow)

    chat = relationship("ChatSession", back_populates="messages")

    __table_args__ = (Index("idx_session_created", "session_id", "created_at"),)


# ---------------------------------------------------------------------------
# New tables (created automatically by init_db(); existing tables are untouched)
# ---------------------------------------------------------------------------

class Document(Base):
    """A file a user uploaded to their private knowledge base."""

    __tablename__ = "documents"

    id = Column(String(36), primary_key=True, default=new_id)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(10), nullable=False)
    size_bytes = Column(Integer, default=0)
    num_chunks = Column(Integer, default=0)
    num_tokens = Column(Integer, default=0)
    created_at = Column(DateTime, default=utcnow)


class UserFact(Base):
    """A durable fact about the user (preferences, background) used for personalisation."""

    __tablename__ = "user_facts"

    id = Column(String(36), primary_key=True, default=new_id)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    fact = Column(Text, nullable=False)
    source_session_id = Column(String(36), nullable=True)
    created_at = Column(DateTime, default=utcnow)
