import uuid
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import Document, User, DocumentActivationHistory
from app.api.deps import get_current_admin
from app.db.supabase import supabase
from app.core.config import settings
from typing import Optional
from app.schemas.document import DocumentResponse, DocumentListResponse, DocumentDetailResponse, DocumentUpdateRequest
from app.services.ingestion_service import process_data_ingestion
from app.utils.helpers import byte_formatter, get_wib_now
from datetime import datetime

router = APIRouter(prefix="/api/admin/documents", tags=["Admin Documents"])

MAX_FILE_SIZE = 10 * 1024 * 1024  #10MB
ALLOWED_TYPES = [
  "application/pdf", 
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "text/plain",
  "image/jpeg",
  "image/png",
  "image/webp"
]

@router.get("/", response_model=DocumentListResponse)
def get_all_documents(
  search: Optional[str] = None,
  type: Optional[str] = None,
  status: Optional[str] = None, 
  processing_status: Optional[str] = None,
  db: Session = Depends(get_db)
):
  query = db.query(Document)
  query = query.filter(Document.deleted_at.is_(None))
  
  if search:
    query = query.filter(Document.title.ilike(f"%{search}%"))
  if type and type != "All":
    query = query.filter(Document.type.ilike(f"%{type.lower()}%"))
  if status and status != "All":
    query = query.filter(Document.status == int(status))
  if processing_status and processing_status != "All":
    query = query.filter(Document.processing_status == processing_status)
  docs = query.order_by(Document.created_at.desc()).all()

  formatted_docs = []
  for doc in docs:
    formatted_docs.append({
      "id": doc.doc_id,
      "title": doc.title,
      "type": doc.type,
      "status": doc.status,
      "processing_status": doc.processing_status,
      "uploaded": doc.created_at.strftime("%Y-%m-%d") if doc.created_at else "-",
      "file_size": byte_formatter(doc.file_size)
    })    
  return {"status": "success", "data": formatted_docs}

@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
  background_tasks: BackgroundTasks,
  title: str = Form(...),
  doc_type: str = Form(...),
  file: UploadFile = File(...),
  db: Session = Depends(get_db),
  current_admin: User = Depends(get_current_admin)
):
  if file.content_type not in ALLOWED_TYPES:
    raise HTTPException(status_code=400, detail="File type is not supported")

  file_content = await file.read()
  file_size = len(file_content)
  if file_size > MAX_FILE_SIZE:
    raise HTTPException(status_code=400, detail="Maximum file size is 10MB")

  try:
    file_extension = file.filename.split('.')[-1]
    unique_filename = f"{uuid.uuid4()}.{file_extension}"

    supabase.storage.from_(settings.SUPABASE_BUCKET_NAME).upload(
      path=unique_filename,
      file=file_content,
      file_options={"content-type": file.content_type}
    )
    public_url = supabase.storage.from_(settings.SUPABASE_BUCKET_NAME).get_public_url(unique_filename)
      
  except Exception as e:
    raise HTTPException(status_code=500, detail=f"Failed to upload file to storage: {str(e)}")

  try:
    new_doc = Document(
      title=title,
      type=doc_type,
      file_path=public_url,
      file_size=file_size,
      uploaded_by=current_admin.user_id,
      status=1,
      processing_status="processing",
      created_at=get_wib_now(),
    )
    db.add(new_doc)
    db.commit()
    db.refresh(new_doc)

    background_tasks.add_task(
      process_data_ingestion,
      doc_id=new_doc.doc_id,
      file_content=file_content,
      doc_type=file.content_type,
    )

    return DocumentResponse(
      message="Document uploaded successfully. Processing knowledge...",
      doc_id=new_doc.doc_id,
      file_path=new_doc.file_path,
      processing_status="processing"
    )
    
  except Exception as e:
    db.rollback()
    supabase.storage.from_(settings.SUPABASE_BUCKET_NAME).remove([unique_filename])
    raise HTTPException(status_code=500, detail=f"Failed to save to the main database: {str(e)}")
  
@router.get("/{doc_id}", response_model=DocumentDetailResponse)
def get_document(doc_id: int, db: Session = Depends(get_db)):
  doc = db.query(Document).filter(Document.doc_id == doc_id).first()
  if not doc:
    raise HTTPException(status_code=404, detail="Document not found")
  
  return {
    "status": "success",
    "data": {
      "id": doc.doc_id,
      "title": doc.title,
      "type": doc.type,
      "status": doc.status
    }
  }

@router.patch("/{doc_id}")
def update_document(
  doc_id: int, 
  payload: DocumentUpdateRequest,
  db: Session = Depends(get_db),
  current_admin: User = Depends(get_current_admin)
):
  doc = db.query(Document).filter(Document.doc_id == doc_id).first()
  if not doc:
    raise HTTPException(status_code=404, detail="Document not found")

  if doc.status != payload.status:
    action_type = "activated" if payload.status == 1 else "deactivated"
    history_log = DocumentActivationHistory(
      doc_id=doc_id,
      action=action_type,
      performed_by=current_admin.user_id,
      reason="Update status document",
      timestamp=get_wib_now()
    )
    db.add(history_log)

  doc.title = payload.title
  doc.type = payload.type
  doc.status = payload.status
  doc.updated_at = get_wib_now()
  
  db.commit()
  return {"status": "success", "message": "Document updated successfully"}

@router.delete("/{doc_id}")
def delete_document(
  doc_id: int, 
  db: Session = Depends(get_db),
  current_admin: User = Depends(get_current_admin)
):
  doc = db.query(Document).filter(Document.doc_id == doc_id).first()
  if not doc or doc.deleted_at is not None:
    raise HTTPException(status_code=404, detail="Document not found")
  
  history_log = DocumentActivationHistory(
    doc_id=doc_id,
    action="deleted",
    performed_by=current_admin.user_id,
    reason="Document was deleted",
    timestamp=get_wib_now()
  )
  db.add(history_log)

  doc.deleted_at = get_wib_now()
  
  db.commit()
  return {"status": "success", "message": "Document deleted successfully"}