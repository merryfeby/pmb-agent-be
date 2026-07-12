from sqlalchemy import Column, Integer, String, DateTime, func
from app.db.session import Base


class TokenUsageLog(Base):
  __tablename__ = "token_usage_logs"

  id = Column(Integer, primary_key=True, autoincrement=True)
  session_id = Column(String, nullable=False, index=True)
  user_id = Column(String, nullable=True, index=True)
  agent_name = Column(String, nullable=False) 
  model_name = Column(String, nullable=False)
  prompt_tokens = Column(Integer, default=0)
  candidates_tokens = Column(Integer, default=0)
  total_tokens = Column(Integer, default=0)
  created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)