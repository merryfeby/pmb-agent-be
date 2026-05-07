from sqlalchemy import (
    Column,
    Integer,
    TIMESTAMP,
    String,
    Text,
    Boolean,
    ForeignKey
)

from sqlalchemy.dialects.postgresql import JSONB

from sqlalchemy.orm import relationship

from app.core.database import Base


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    message_id = Column(Integer, primary_key=True)

    session_id = Column(
        Integer,
        ForeignKey("chat_sessions.session_id", ondelete="CASCADE")
    )

    role = Column(String(10))

    content = Column(Text, nullable=False)

    response_time_ms = Column(Integer)

    prompt_tokens = Column(Integer)

    completion_tokens = Column(Integer)

    sources = Column(JSONB)

    is_answered = Column(Boolean, default=True)

    created_at = Column(TIMESTAMP)

    session = relationship(
        "ChatSession",
        back_populates="messages"
    )