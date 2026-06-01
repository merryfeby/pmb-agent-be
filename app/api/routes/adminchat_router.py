from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from app.db.session import get_db
from app.db.models import ChatSession
from app.schemas.chat import ChatSessionResponse, ChatSessionDetail

router = APIRouter(prefix="/api/admin/chats", tags=["Admin Chats"])

@router.get("/history", response_model=List[ChatSessionResponse])
def get_chat_history(db: Session = Depends(get_db)):
  subquery = (
    db.query(
      ChatSession.user_id,
      func.max(ChatSession.last_message_at).label("latest_time"))
    .filter(ChatSession.user_id.isnot(None))
    .group_by(ChatSession.user_id)
    .subquery()
  )
  sessions = (
    db.query(ChatSession)
    .join(
      subquery,
      (ChatSession.user_id == subquery.c.user_id) &
      (ChatSession.last_message_at == subquery.c.latest_time))
    .options(joinedload(ChatSession.user))
    .order_by(ChatSession.last_message_at.desc())
    .all()
  )

  result = []

  for s in sessions:
    u_name = s.user.name or s.user.username or "Registered User"
    result.append({
      "id": str(s.session_uuid),
      "user_id": s.user_id,
      "guest_id": None,
      "user": u_name,
      "email": s.user.email,
      "type": "Registered",
      "time": (
          s.last_message_at + timedelta(hours=7)
      ).strftime("%Y-%m-%d %H:%M")
    })
  return result

@router.get("/sessions", response_model=List[ChatSessionDetail])
def get_user_chat_sessions(
  user_id: Optional[int] = None,
  guest_id: Optional[str] = None,
  db: Session = Depends(get_db)
):
  if not user_id and not guest_id:
    raise HTTPException(status_code=400, detail="Must provide user_id or guest_id")

  query = db.query(ChatSession).options(joinedload(ChatSession.messages))
  
  if user_id:
    query = query.filter(ChatSession.user_id == user_id)
  if guest_id:
    query = query.filter(ChatSession.guest_id == guest_id)
      
  sessions = query.order_by(ChatSession.last_message_at.desc()).all()
  
  result = []
  for s in sessions:

    msgs = sorted(s.messages, key=lambda m: m.created_at)

    actual_start = msgs[0].created_at

    if actual_start:
      start_date = (actual_start + timedelta(hours=7)).strftime("%d %B %Y")
      start_time = (actual_start + timedelta(hours=7)).strftime("%I:%M %p")
    else:
      start_date = "-"
      start_time = "-"
    
    preview = "No messages"
    for m in msgs:
      if m.role == "user":
        preview = m.content[:45] + ("..." if len(m.content) > 45 else "")
        break
            
    formatted_msgs = []
    for m in msgs:
      formatted_msgs.append({
        "role": "bot" if m.role == "model" else m.role,
        "text": m.content,
        "time": (m.created_at + timedelta(hours=7)).strftime("%I:%M %p") if m.created_at else "-"
      })
        
    result.append({
      "id": str(s.session_uuid),
      "date": start_date,
      "time": start_time,
      "preview": preview,
      "messages": formatted_msgs
    })
      
  return result