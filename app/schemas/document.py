from pydantic import BaseModel
from typing import Optional
from typing import List

class DocumentBase(BaseModel):
  title: str
  content: str
  source: Optional[str] = None  

class DocumentResponse(BaseModel):
  message: str
  doc_id: int
  file_path: str
  processing_status: str

class DocumentItem(BaseModel):
  id: int
  title: str
  type: str
  processing_status: str
  status: int
  uploaded: str
  file_size: str

class DocumentListResponse(BaseModel):
  status: str
  data: List[DocumentItem]

class DocumentUpdateRequest(BaseModel):
  title: str
  type: str
  status: int

class DocumentDetail(BaseModel):
  id: int
  title: str
  type: str
  status: int

  class Config:
    from_attributes = True

class DocumentDetailResponse(BaseModel):
  status: str
  data: DocumentDetail
