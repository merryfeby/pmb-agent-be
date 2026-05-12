from sqlalchemy import (
    Column,
    Integer,
    TIMESTAMP,
    Text,
    ForeignKey,
    func
)

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector
from app.db.session import Base


class DocumentChunk(Base):
  __tablename__ = "document_chunks"

  chunk_id = Column(Integer, primary_key=True)
  doc_id = Column(
    Integer,
    ForeignKey("documents.doc_id", ondelete="CASCADE")
  )
  chunk_text = Column(Text, nullable=False)
  embedding = Column(Vector(768))
  chunk_order = Column(Integer)
  chunk_metadata = Column(JSONB, default={})
  created_at = Column(TIMESTAMP, server_default=func.now(), nullable=False)
  document = relationship(
    "Document",
    back_populates="chunks"
  )