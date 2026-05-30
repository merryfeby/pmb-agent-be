import uuid

from sqlalchemy import (
  Column,
  Integer,
  TIMESTAMP,
  String,
  ForeignKey,
  func
)

from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.session import Base

class ChatSession(Base):
  __tablename__ = "chat_sessions"

  session_id = Column(Integer, primary_key=True)
  session_uuid = Column(
    UUID(as_uuid=True),
    default=uuid.uuid4,
    unique=True,
    nullable=False
  )
  user_id = Column(
    Integer,
    ForeignKey("users.user_id", ondelete="CASCADE"),
    nullable=True
  )
  guest_id = Column(
    UUID(as_uuid=True),
    nullable=True
  )
  title = Column(String(255))
  started_at = Column(TIMESTAMP, server_default=func.now())
  last_message_at = Column(TIMESTAMP, server_default=func.now())
  ended_at = Column(TIMESTAMP)
  total_messages = Column(Integer, nullable=False, default=0)

  user = relationship(
    "User", 
    back_populates="sessions"
  )

  messages = relationship(
    "ChatMessage",
    back_populates="session"
  )