from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Dict, Any

class ChatRequest(BaseModel):
  message: str = Field(..., description="Pesan teks dari user")

class ChatInteractionResponse(BaseModel):
  reply: str
  sources: Optional[List[Dict[str, Any]]] = None
  response_time_ms: Optional[int] = None
  model_config = ConfigDict(from_attributes=True)

class ChatSessionResponse(BaseModel):
  id: str
  user_id: Optional[int]
  guest_id: Optional[str]
  user: str
  email: str
  type: str
  time: str

  class Config:
    from_attributes = True


class ChatMessageDetail(BaseModel):
  role: str
  text: str
  time: str

class ChatSessionDetail(BaseModel):
  id: str
  date: str
  time: str
  preview: str
  messages: List[ChatMessageDetail]

  class Config:
    from_attributes = True