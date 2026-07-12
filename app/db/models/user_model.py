from sqlalchemy import (
  Column,
  Integer,
  String,
  Boolean,
  TIMESTAMP,
  Text,
  func
)

from sqlalchemy.orm import relationship
from app.db.session import Base


class User(Base):
  __tablename__ = "users"

  user_id = Column(Integer, primary_key=True, index=True)
  email = Column(String(255), unique=True, nullable=False)
  username = Column(String(100), unique=True)
  password = Column(String(255))
  name = Column(String(150))
  phone = Column(String(50))
  city = Column(String)
  origin_institution = Column(String)
  avatar_url = Column(Text)
  role = Column(Integer, default=2)
  status = Column(Integer, default=1)
  created_at = Column(TIMESTAMP, server_default=func.now(), nullable=False)
  updated_at = Column(TIMESTAMP, server_default=func.now(), nullable=False)
  deleted_at = Column(TIMESTAMP)

  sessions = relationship(
    "ChatSession",
    back_populates="user"
  )

  documents = relationship(
    "Document",
    back_populates="uploader"
  )