from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    TIMESTAMP,
    ForeignKey,
    func
)

from app.db.session import Base


class SystemLog(Base):
  __tablename__ = "system_logs"

  log_id = Column(Integer, primary_key=True)
  log_type = Column(String(20))
  message = Column(Text)
  user_id = Column(
    Integer,
    ForeignKey("users.user_id"),
    nullable=True
  )
  created_at = Column(TIMESTAMP, server_default=func.now(), nullable=False)