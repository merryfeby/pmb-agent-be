from pydantic import BaseModel, UUID4, ConfigDict, Field
from typing import Optional, List, Dict, Any

class ChatRequest(BaseModel):
  message: str = Field(..., description="Pesan teks dari user")

class ChatInteractionResponse(BaseModel):
  reply: str
  sources: Optional[List[Dict[str, Any]]] = None
  response_time_ms: Optional[int] = None
  model_config = ConfigDict(from_attributes=True)