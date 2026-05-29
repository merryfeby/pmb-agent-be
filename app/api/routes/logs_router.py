from fastapi import APIRouter, Depends
from typing import List
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import Document, User, DocumentActivationHistory, MostAskedQuestion
from app.schemas.logs import QuestionResponse, UpdateLogResponse, UploadLogResponse
from app.utils.helpers import byte_formatter

router = APIRouter(prefix="/api/admin/logs", tags=["Logs"])

@router.get("/most-asked-questions", response_model=List[QuestionResponse])
def get_most_asked_questions(db: Session = Depends(get_db)):
  questions_query = db.query(MostAskedQuestion).order_by(
    MostAskedQuestion.frequency.desc()).all()
  
  result = []
  for q in questions_query:
    result.append({
      "id": q.id,
      "question": q.question_text,
      "count": q.frequency,
      "last_asked": q.last_asked.strftime("%Y-%m-%d %H:%M") if q.last_asked else "-"
    })
  return result


@router.get("/recent-updates", response_model=List[UpdateLogResponse])
def get_recent_updates(db: Session = Depends(get_db)):
  recent_history = db.query(
    DocumentActivationHistory, Document.title, User.name
  ).join( Document, DocumentActivationHistory.doc_id == Document.doc_id
  ).join( User, DocumentActivationHistory.performed_by == User.user_id
  ).order_by( DocumentActivationHistory.timestamp.desc()
  ).all()
  
  result = []
  for hist, doc_title, admin_name in recent_history:
    if hist.action == "deleted":
      log_type = "DELETED"
      action_text = "deleted"
    elif hist.action == "deactivated":
      log_type = "WARNING"
      action_text = "deactivated"
    else:
      log_type = "ACTIVE"
      action_text = "activated" if hist.action == "activated" else hist.action

    msg = f'Document "{doc_title}" was {action_text} successfully'
    time_str = hist.timestamp.strftime("%Y-%m-%d %H:%M") if hist.timestamp else "-"
    
    result.append({
      "id": hist.history_id,
      "type": log_type,
      "message": msg,
      "time": time_str,
      "admin_name": admin_name
    })
  return result


@router.get("/recent-uploads", response_model=List[UploadLogResponse])
def get_recent_uploads(db: Session = Depends(get_db)):
  uploads_query = db.query(
    Document, User.name
  ).join( User, Document.uploaded_by == User.user_id
  ).filter( Document.deleted_at.is_(None)
  ).order_by( Document.created_at.desc()
  ).all()
  
  result = []
  for doc, admin_name in uploads_query:
    result.append({
      "id": doc.doc_id,
      "title": doc.title,
      "type": doc.type if doc.type else "UNKNOWN",
      "file_size": byte_formatter(doc.file_size),
      "admin_name": admin_name,
      "uploaded_at": doc.created_at.strftime("%Y-%m-%d %H:%M") if doc.created_at else "-"
    })
  return result