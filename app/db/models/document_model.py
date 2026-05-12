from sqlalchemy import (
  Column,
  Integer,
  String,
  TIMESTAMP,
  Text,
  BigInteger,
  ForeignKey,
  func
)

from sqlalchemy.orm import relationship
from app.db.session import Base

class Document(Base):
  __tablename__ = "documents"

  doc_id = Column(Integer, primary_key=True, index=True)
  title = Column(String(500), nullable=False)
  type = Column(String(20))
  category = Column(String(100))
  file_path = Column(Text)
  file_size = Column(BigInteger)
  status = Column(Integer, default=1)
  processing_status = Column(String(20), default="pending")
  chunk_count = Column(Integer, default=0)
  uploaded_by = Column(Integer, ForeignKey("users.user_id"))
  last_used = Column(TIMESTAMP)
  created_at = Column(TIMESTAMP, server_default=func.now(), nullable=False)
  updated_at = Column(TIMESTAMP, server_default=func.now(), nullable=False)
  deleted_at = Column(TIMESTAMP)

  uploader = relationship(
    "User",
    back_populates="documents"
  )
  
  chunks = relationship(
    "DocumentChunk",
    back_populates="document"
  )