import uuid
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.db.session import get_db
from app.db.models import ChatSession, ChatMessage
from app.schemas.chat import ChatRequest, ChatInteractionResponse
from app.core.security import verify_token
from app.services.agent import pmb_agent
from google.adk.runners import InMemoryRunner
from google.genai import types
import asyncio
import time

router = APIRouter(prefix="/api/chat", tags=["Chat Agent"])

runner = InMemoryRunner(agent=pmb_agent)
app_name = runner.app_name  
 
_active_sessions: set[str] = set()
 
async def get_or_create_session(user_id: str, session_id: str) -> None:
  cache_key = f"{user_id}:{session_id}"
  if cache_key in _active_sessions:
    return

  try:
    result = runner.session_service.create_session(
      app_name=app_name,
      user_id=user_id,
      session_id=session_id,
    )
    if asyncio.iscoroutine(result):
      await result
    _active_sessions.add(cache_key)

  except Exception as e:
    err_msg = str(e).lower()
    if "already exists" in err_msg or "duplicate" in err_msg:
      _active_sessions.add(cache_key)
    else:
      print(f"[WARN] create_session: {e}")
      _active_sessions.add(cache_key)

 

@router.post("/{session_id}", response_model=ChatInteractionResponse)
async def get_chat_session(
  session_id: str,
  request: ChatRequest,
  authorization: Optional[str] = Header(None),
  x_guest_id: Optional[str] = Header(None),
  db: Session = Depends(get_db),
):
  start_time = datetime.utcnow()
  user_id: Optional[int] = None
  guest_uuid: Optional[uuid.UUID] = None

  if authorization and authorization.startswith("Bearer "):
    token = authorization.split(" ")[1]
    user_data = verify_token(token)
    if user_data:
      user_id = int(user_data.get("sub"))

  if not user_id:
    if not x_guest_id:
      raise HTTPException(
        status_code=401,
        detail="Unauthorized: No valid authentication provided",
      )
    try:
      guest_uuid = uuid.UUID(x_guest_id)
    except ValueError:
      raise HTTPException(
        status_code=400,
        detail="Invalid Guest ID format. Must be a valid UUID",
      )

  try:
    session_uuid_obj = uuid.UUID(session_id)
  except ValueError:
    raise HTTPException(
      status_code=400,
      detail="Invalid Session UUID format. Must be a valid UUID",
    )

  t_db = time.perf_counter()

  chat_session = (
    db.query(ChatSession)
    .filter(ChatSession.session_uuid == session_uuid_obj)
    .first()
  )

  if not chat_session:
    chat_title = (
        request.message[:50] + "..."
        if len(request.message) > 50
        else request.message
    )
    chat_session = ChatSession(
        session_uuid=session_uuid_obj,
        user_id=user_id,
        guest_id=guest_uuid,
        title=chat_title,
        total_messages=0,
    )
    db.add(chat_session)
    db.flush()  

  user_msg = ChatMessage(
    session_id=chat_session.session_id,
    role="user",
    content=request.message,
  )
  db.add(user_msg)
  chat_session.total_messages += 1
  db.commit()
  db.refresh(chat_session)

  print(f"[TIMER] db_setup: {(time.perf_counter() - t_db)*1000:.0f}ms")

  agent_reply = "Maaf, agent sedang tidak dapat memberikan respons"
  prompt_tokens = 0
  completion_tokens = 0
  retrieved_sources: list = []

  active_user_id = str(user_id) if user_id else str(guest_uuid)
  adk_content = types.Content(
      role="user",
      parts=[types.Part(text=request.message)],
  )

  try:
      t_session = time.perf_counter()
      await get_or_create_session(
          user_id=active_user_id,
          session_id=session_id,
      )
      print(f"[TIMER] session_setup: {(time.perf_counter() - t_session)*1000:.0f}ms")

      t_agent = time.perf_counter()
      event_count = 0

      async with asyncio.timeout(30):
        async for event in runner.run_async(
          user_id=active_user_id,
          session_id=session_id,
          new_message=adk_content,
        ):
          event_count += 1
          print(f"[EVENT #{event_count}] {event.__class__.__name__}")

          if (
            event.is_final_response()
            and getattr(event, "content", None)
            and event.content.parts
          ):
            text = event.content.parts[0].text
            if text and text.strip():
              agent_reply = text.strip()
            else:
              agent_reply = (
                "Maaf Kak, informasi tersebut belum tersedia. "
                "Silakan cek di pmb.istts.ac.id ya! 😊"
              )
            print(
              f"[TIMER] agent_reply: {(time.perf_counter() - t_agent)*1000:.0f}ms"
            )

          if hasattr(event, "model_response") and getattr(
            event.model_response, "usage_metadata", None
          ):
            usage = event.model_response.usage_metadata
            prompt_tokens = getattr(usage, "prompt_token_count", 0) or 0
            completion_tokens = (
                getattr(usage, "candidates_token_count", 0) or 0
            )

      print(
        f"[TIMER] agent_total: {(time.perf_counter() - t_agent)*1000:.0f}ms"
        f" | events: {event_count}"
      )

  except asyncio.TimeoutError:
    print("[ERROR] Agent response timeout 30 sec")
    _active_sessions.discard(f"{active_user_id}:{session_id}")
    agent_reply = (
      "Maaf, permintaan memakan waktu terlalu lama. "
      "Coba tanyakan dengan lebih spesifik ya! 😊"
    )

  except Exception as e:
    print(f"[ERROR] agent run: {e}")
    _active_sessions.discard(f"{active_user_id}:{session_id}")
    agent_reply = (
        "Maaf, server sedang sibuk atau jaringan terputus. "
        "Silahkan coba ketik lagi pertanyaannya ya! 😊"
    )

  end_time = datetime.utcnow()
  duration_ms = int((end_time - start_time).total_seconds() * 1000)

  model_msg = ChatMessage(
    session_id=chat_session.session_id,
    role="model",
    content=agent_reply,
    response_time_ms=duration_ms,
    prompt_tokens=prompt_tokens,
    completion_tokens=completion_tokens,
    sources=retrieved_sources,
  )
  db.add(model_msg)
  chat_session.total_messages += 1
  chat_session.last_message_at = func.now()
  db.commit()

  print(f"[TIMER] total_request: {duration_ms}ms")

  return {
    "reply": agent_reply,
    "sources": retrieved_sources,
    "response_time_ms": duration_ms,
  }

@router.get("/sessions")
async def get_user_sessions(
  authorization: Optional[str] = Header(None),
  x_guest_id: Optional[str] = Header(None),
  db: Session = Depends(get_db)
):
  user_id = None
  guest_uuid = None
  
  if authorization and authorization.startswith("Bearer "):
    token = authorization.split(" ")[1]
    user_data = verify_token(token)
    if user_data:
      user_id = int(user_data.get("sub"))
  
  if x_guest_id:
    try:
      guest_uuid = uuid.UUID(x_guest_id)
    except ValueError:
      pass
  if user_id and guest_uuid:
    unlinked_sessions = db.query(ChatSession).filter(
        ChatSession.guest_id == guest_uuid,
        ChatSession.user_id == None
    ).all()
    
    for session in unlinked_sessions:
        session.user_id = user_id
        
    if unlinked_sessions:
        db.commit() 
          
  query = db.query(ChatSession)
  if user_id:
    query = query.filter(ChatSession.user_id == user_id)
  elif guest_uuid:
    query = query.filter(ChatSession.guest_id == guest_uuid)
  else:
    return []

  sessions = query.order_by(ChatSession.last_message_at.desc()).all()
  
  return [
{
      "id": str(s.session_uuid),
      "title": s.title or "Obrolan Baru"
    }
    for s in sessions
  ]

@router.get("/{session_id}/messages")
async def get_chat_history(session_id: str, db: Session = Depends(get_db)):
  try:
    session_uuid_obj = uuid.UUID(session_id)
  except ValueError:
    raise HTTPException(status_code=400, detail="Format Session UUID tidak valid")

  chat_session = db.query(ChatSession).filter(ChatSession.session_uuid == session_uuid_obj).first()
  if not chat_session:
    return []

  messages = db.query(ChatMessage).filter(
    ChatMessage.session_id == chat_session.session_id
  ).order_by(ChatMessage.created_at.asc()).all()

  formatted_history = []
  for msg in messages:
    role_mapped = "bot" if msg.role in ["model", "assistant", "bot"] else "user"
    
    formatted_history.append({
      "id": msg.message_id,
      "role": role_mapped,
      "content": msg.content,
      "timestamp": msg.created_at.strftime("%H:%M") if msg.created_at else datetime.now().strftime("%H:%M")
    })

  return formatted_history