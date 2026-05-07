from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    TIMESTAMP,
    ForeignKey
)

from app.core.database import Base


class DocumentActivationHistory(Base):
    __tablename__ = "document_activation_history"

    history_id = Column(Integer, primary_key=True)

    doc_id = Column(
        Integer,
        ForeignKey("documents.doc_id", ondelete="CASCADE")
    )

    action = Column(String(20))

    performed_by = Column(
        Integer,
        ForeignKey("users.user_id")
    )

    reason = Column(Text)

    timestamp = Column(TIMESTAMP)