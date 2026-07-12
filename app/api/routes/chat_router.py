
import ssl
import uuid
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session
from app.db.session import SessionLocal, get_db
from app.db.models import ChatSession, ChatMessage, User, TokenUsageLog
from app.schemas.chat import ChatRequest, ChatInteractionResponse
from app.core.security import verify_token
from app.services.agent import pmb_agent, guardrail_agent
from google.adk.sessions import DatabaseSessionService, InMemorySessionService
from google.adk.runners import InMemoryRunner, Runner
from google.genai import types
from app.utils.helpers import get_wib_now
from urllib.parse import urlparse, urlunparse, parse_qs, urlencode
import asyncio
import time
import os
import random

router = APIRouter(prefix="/api/chat", tags=["Chat Agent"])

# runner = InMemoryRunner(agent=pmb_agent)
# app_name = runner.app_name  
 
# _active_sessions: set[str] = set()
 
# async def get_or_create_session(user_id: str, session_id: str) -> None:
#   cache_key = f"{user_id}:{session_id}"
#   if cache_key in _active_sessions:
#     return

#   try:
#     result = runner.session_service.create_session(
#       app_name=app_name,
#       user_id=user_id,
#       session_id=session_id,
#     )
#     if asyncio.iscoroutine(result):
#       await result
#     _active_sessions.add(cache_key)

#   except Exception as e:
#     err_msg = str(e).lower()
#     if "already exists" in err_msg or "duplicate" in err_msg:
#       _active_sessions.add(cache_key)
#     else:
#       print(f"[WARN] create_session: {e}")
#       _active_sessions.add(cache_key)

 

# @router.post("/{session_id}", response_model=ChatInteractionResponse)
# async def get_chat_session(
#   session_id: str,
#   request: ChatRequest,
#   authorization: Optional[str] = Header(None),
#   x_guest_id: Optional[str] = Header(None),
#   db: Session = Depends(get_db),
# ):
#   start_time = datetime.utcnow()
#   user_id: Optional[int] = None
#   guest_uuid: Optional[uuid.UUID] = None

#   if authorization and authorization.startswith("Bearer "):
#     token = authorization.split(" ")[1]
#     user_data = verify_token(token)
#     if user_data:
#       user_id = int(user_data.get("sub"))

#   if not user_id:
#     if not x_guest_id:
#       raise HTTPException(
#         status_code=401,
#         detail="Unauthorized: No valid authentication provided",
#       )
#     try:
#       guest_uuid = uuid.UUID(x_guest_id)
#     except ValueError:
#       raise HTTPException(
#         status_code=400,
#         detail="Invalid Guest ID format. Must be a valid UUID",
#       )

#   try:
#     session_uuid_obj = uuid.UUID(session_id)
#   except ValueError:
#     raise HTTPException(
#       status_code=400,
#       detail="Invalid Session UUID format. Must be a valid UUID",
#     )

#   t_db = time.perf_counter()

#   chat_session = (
#     db.query(ChatSession)
#     .filter(ChatSession.session_uuid == session_uuid_obj)
#     .first()
#   )

#   if not chat_session:
#     chat_title = (
#         request.message[:50] + "..."
#         if len(request.message) > 50
#         else request.message
#     )
#     chat_session = ChatSession(
#         session_uuid=session_uuid_obj,
#         user_id=user_id,
#         guest_id=guest_uuid,
#         title=chat_title,
#         total_messages=0,
#     )
#     db.add(chat_session)
#     db.flush()  

#   user_msg = ChatMessage(
#     session_id=chat_session.session_id,
#     role="user",
#     content=request.message,
#   )
#   db.add(user_msg)
#   chat_session.total_messages += 1
#   db.commit()
#   db.refresh(chat_session)

#   print(f"[TIMER] db_setup: {(time.perf_counter() - t_db)*1000:.0f}ms")

#   agent_reply = "Maaf, agent sedang tidak dapat memberikan respons"

#   active_user_id = str(user_id) if user_id else str(guest_uuid)
#   adk_content = types.Content(
#     role="user",
#     parts=[types.Part(text=request.message)],
#   )

#   try:
#       t_session = time.perf_counter()
#       await get_or_create_session(
#         user_id=active_user_id,
#         session_id=session_id,
#       )
#       print(f"[TIMER] session_setup: {(time.perf_counter() - t_session)*1000:.0f}ms")

#       t_agent = time.perf_counter()
#       event_count = 0

#       async with asyncio.timeout(30):
#         async for event in runner.run_async(
#           user_id=active_user_id,
#           session_id=session_id,
#           new_message=adk_content,
#         ):
#           event_count += 1
#           print(f"[EVENT #{event_count}] {event.__class__.__name__}")

#           if (
#             event.is_final_response()
#             and getattr(event, "content", None)
#             and event.content.parts
#           ):
#             text = event.content.parts[0].text
#             if text and text.strip():
#               agent_reply = text.strip()
#             else:
#               agent_reply = (
#                 "Maaf Kak, informasi tersebut belum tersedia. "
#                 "Silakan cek di pmb.istts.ac.id ya! 😊"
#               )
#             print(
#               f"[TIMER] agent_reply: {(time.perf_counter() - t_agent)*1000:.0f}ms"
#             )

#       print(
#         f"[TIMER] agent_total: {(time.perf_counter() - t_agent)*1000:.0f}ms"
#         f" | events: {event_count}"
#       )

#   except asyncio.TimeoutError:
#     print("[ERROR] Agent response timeout 30 sec")
#     _active_sessions.discard(f"{active_user_id}:{session_id}")
#     agent_reply = (
#       "Maaf, permintaan memakan waktu terlalu lama. "
#       "Coba tanyakan dengan lebih spesifik ya! 😊"
#     )

#   except Exception as e:
#     print(f"[ERROR] agent run: {e}")
#     _active_sessions.discard(f"{active_user_id}:{session_id}")
#     agent_reply = (
#         "Maaf, server sedang sibuk atau jaringan terputus. "
#         "Silahkan coba ketik lagi pertanyaannya ya! 😊"
#     )

#   end_time = datetime.utcnow()
#   duration_ms = int((end_time - start_time).total_seconds() * 1000)

#   model_msg = ChatMessage(
#     session_id=chat_session.session_id,
#     role="model",
#     content=agent_reply,
#     response_time_ms=duration_ms,
#   )

#   db.add(model_msg)
#   chat_session.total_messages += 1
#   chat_session.last_message_at = get_wib_now()
#   db.commit()

#   print(f"[TIMER] total_request: {duration_ms}ms")

#   return {
#     "reply": agent_reply,
#     "response_time_ms": duration_ms,
#   }

#PEMBATAS

# guardrail_runner = InMemoryRunner(agent=guardrail_agent)
# pmb_runner = InMemoryRunner(agent=pmb_agent)

# app_name = pmb_runner.app_name

# _active_sessions: set[str] = set()

# async def get_or_create_session(runner, user_id: str, session_id: str) -> None:
#   cache_key = f"{user_id}:{session_id}"
#   if cache_key in _active_sessions:
#     return

#   try:
#     result = runner.session_service.create_session(
#       app_name=runner.app_name,
#       user_id=user_id,
#       session_id=session_id,
#     )
#     if asyncio.iscoroutine(result):
#       await result
#     _active_sessions.add(cache_key)

#   except Exception as e:
#     err_msg = str(e).lower()
#     if "already exists" in err_msg or "duplicate" in err_msg:
#       _active_sessions.add(cache_key)
#     else:
#       print(f"[WARN] create_session: {e}")
#       _active_sessions.add(cache_key)


# async def run_with_guardrail(user_id: str, session_id: str, message: str) -> str:
#   guardrail_content = types.Content(
#     role="user",
#     parts=[types.Part(text=message)]
#   )

#   guardrail_verdict = "SAFE"

#   await get_or_create_session(guardrail_runner, user_id, f"guard_{session_id}")

#   async for event in guardrail_runner.run_async(
#     user_id=user_id,
#     session_id=f"guard_{session_id}",
#     new_message=guardrail_content,
#   ):
#     if event.is_final_response() and event.content and event.content.parts:
#       guardrail_verdict = event.content.parts[0].text.strip().upper()

#   if "UNSAFE" in guardrail_verdict:
#     return "Maaf, saya hanya bisa membantu pertanyaan seputar PMB ISTTS ya! 😊"

#   pmb_content = types.Content(
#     role="user",
#     parts=[types.Part(text=message)]
#   )

#   await get_or_create_session(pmb_runner, user_id, session_id)

#   agent_reply = ""

#   async for event in pmb_runner.run_async(
#     user_id=user_id,
#     session_id=session_id,
#     new_message=pmb_content,
#   ):
#     if event.is_final_response() and event.content and event.content.parts:
#       text = event.content.parts[0].text.strip()
#       if text:
#         agent_reply = text

#   if agent_reply:
#     return agent_reply

#   return "Maaf Kak, informasi tersebut belum tersedia. Silakan cek di pmb.istts.ac.id ya! 😊"


# @router.post("/{session_id}", response_model=ChatInteractionResponse)
# async def get_chat_session(
#   session_id: str,
#   request: ChatRequest,
#   authorization: Optional[str] = Header(None),
#   x_guest_id: Optional[str] = Header(None),
#   db: Session = Depends(get_db),
# ):
#   start_time = datetime.utcnow()
#   user_id: Optional[int] = None
#   guest_uuid: Optional[uuid.UUID] = None

#   if authorization and authorization.startswith("Bearer "):
#     token = authorization.split(" ")[1]
#     user_data = verify_token(token)
#     if user_data:
#       user_id = int(user_data.get("sub"))

#   if not user_id:
#     if not x_guest_id:
#       raise HTTPException(
#         status_code=401,
#         detail="Unauthorized: No valid authentication provided",
#       )
#     try:
#       guest_uuid = uuid.UUID(x_guest_id)
#     except ValueError:
#       raise HTTPException(
#         status_code=400,
#         detail="Invalid Guest ID format. Must be a valid UUID",
#       )

#   try:
#     session_uuid_obj = uuid.UUID(session_id)
#   except ValueError:
#     raise HTTPException(
#       status_code=400,
#       detail="Invalid Session UUID format. Must be a valid UUID",
#     )

#   t_db = time.perf_counter()

#   chat_session = (
#     db.query(ChatSession)
#     .filter(ChatSession.session_uuid == session_uuid_obj)
#     .first()
#   )

#   if not chat_session:
#     chat_title = (
#       request.message[:50] + "..."
#       if len(request.message) > 50
#       else request.message
#     )
#     chat_session = ChatSession(
#       session_uuid=session_uuid_obj,
#       user_id=user_id,
#       guest_id=guest_uuid,
#       title=chat_title,
#       total_messages=0,
#     )
#     db.add(chat_session)
#     db.flush()

#   user_msg = ChatMessage(
#     session_id=chat_session.session_id,
#     role="user",
#     content=request.message,
#   )
#   db.add(user_msg)
#   chat_session.total_messages += 1
#   db.commit()
#   db.refresh(chat_session)

#   print(f"[TIMER] db_setup: {(time.perf_counter() - t_db)*1000:.0f}ms")

#   agent_reply = "Maaf, agent sedang tidak dapat memberikan respons"

#   active_user_id = str(user_id) if user_id else str(guest_uuid)

#   needs_profile = False
#   if user_id:
#     user = db.query(User).filter(User.user_id == user_id).first()
#     if user and (not user.phone or not user.city or not user.origin_institution):
#       needs_profile = True

#   if needs_profile:
#     enrichment_msg = (
#       f"[SYSTEM: Ini adalah sesi chat pertama user ini. "
#       f"User belum mengisi data profil (phone, kota, asal institusi). "
#       f"user_id={user_id}]\n\n{request.message}"
#     )
#   else:
#     enrichment_msg = request.message

#   if user_id:
#     await get_or_create_session(pmb_runner, active_user_id, session_id)
#     session_obj = await pmb_runner.session_service.get_session(
#       app_name=pmb_runner.app_name,
#       user_id=active_user_id,
#       session_id=session_id,
#     )
#     if session_obj:
#       session_obj.state["user_id"] = str(user_id)

#   try:
#     t_agent = time.perf_counter()

#     async with asyncio.timeout(30):
#       agent_reply = await run_with_guardrail(
#         user_id=active_user_id,
#         session_id=session_id,
#         message=enrichment_msg,
#       )

#     print(f"[TIMER] agent_total: {(time.perf_counter() - t_agent)*1000:.0f}ms")

#   except asyncio.TimeoutError:
#     print("[ERROR] Agent response timeout 30 sec")
#     _active_sessions.discard(f"{active_user_id}:{session_id}")
#     _active_sessions.discard(f"{active_user_id}:guard_{session_id}")
#     agent_reply = (
#       "Maaf, permintaan memakan waktu terlalu lama. "
#       "Coba tanyakan dengan lebih spesifik ya! 😊"
#     )

#   except Exception as e:
#     err_msg = str(e)
#     print(f"[ERROR] agent run: {err_msg}")
#     _active_sessions.discard(f"{active_user_id}:{session_id}")
#     _active_sessions.discard(f"{active_user_id}:guard_{session_id}")
#     if "429" in err_msg or "resource_exhausted" in err_msg.lower():
#       agent_reply = (
#         "Maaf, sistem sedang dalam kapasitas tinggi. "
#         "Silakan coba beberapa saat lagi ya! 😊"
#       )
#     else:
#       agent_reply = (
#         "Maaf, server sedang sibuk atau jaringan terputus. "
#         "Silahkan coba ketik lagi pertanyaannya ya! 😊"
#       )

#   end_time = datetime.utcnow()
#   duration_ms = int((end_time - start_time).total_seconds() * 1000)

#   model_msg = ChatMessage(
#     session_id=chat_session.session_id,
#     role="model",
#     content=agent_reply,
#     response_time_ms=duration_ms,
#   )

#   db.add(model_msg)
#   chat_session.total_messages += 1
#   chat_session.last_message_at = get_wib_now()
#   db.commit()

#   print(f"[TIMER] total_request: {duration_ms}ms")

#   return {
#     "reply": agent_reply,
#     "response_time_ms": duration_ms,
#   }

_raw_db_url = os.environ["DATABASE_URL"]

if _raw_db_url.startswith("postgresql://"):
  ADK_DB_URL = _raw_db_url.replace("postgresql://", "postgresql+asyncpg://", 1)
elif _raw_db_url.startswith("postgres://"):
  ADK_DB_URL = _raw_db_url.replace("postgres://", "postgresql+asyncpg://", 1)
else:
  ADK_DB_URL = _raw_db_url

parsed = urlparse(ADK_DB_URL)
query_params = parse_qs(parsed.query)
query_params.pop("sslmode", None)
new_query = urlencode(query_params, doseq=True)
ADK_DB_URL = urlunparse(parsed._replace(query=new_query))

ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

session_service = DatabaseSessionService(
  db_url=ADK_DB_URL,
  connect_args={
    "ssl": ssl_context,
    "statement_cache_size": 0,
  },
  pool_size=10,
  max_overflow=15,
  pool_pre_ping=False,
  pool_recycle=300,
)

guardrail_runner = Runner(
  agent=guardrail_agent,
  app_name="pmb_guardrail",
  session_service=InMemorySessionService(),
)
pmb_runner = Runner(
  agent=pmb_agent,
  app_name="pmb_assistant",
  session_service=session_service,
)

app_name = pmb_runner.app_name

_active_sessions: set[str] = set()
_concurrency_limiter = asyncio.Semaphore(5)

def _log_token_usage(session_id: str, user_id: str, agent_name: str, model_name: str, usage_metadata) -> None:
  """Simpan token usage ke DB. Dipanggil di background, tidak nge-block response."""
  if not usage_metadata:
    return
  try:
    with SessionLocal() as db:
      log_entry = TokenUsageLog(
        session_id=session_id,
        user_id=user_id,
        agent_name=agent_name,
        model_name=model_name,
        prompt_tokens=usage_metadata.prompt_token_count or 0,
        candidates_tokens=usage_metadata.candidates_token_count or 0,
        total_tokens=usage_metadata.total_token_count or 0,
      )
      db.add(log_entry)
      db.commit()
  except Exception as e:
    print(f"[ERROR] _log_token_usage: {e}")

async def _run_with_retry(coro_func, max_retries=2):
  """Retry untuk error transient: rate limit (429), connection reset, dll."""
  last_exception = None
  for attempt in range(max_retries + 1):
    try:
      return await coro_func()
    except Exception as e:
      err_msg = str(e).lower()
      is_retryable = (
        "429" in err_msg
        or "resource_exhausted" in err_msg
        or "connection" in err_msg
        or "timeout" in err_msg
      )
      last_exception = e
      if not is_retryable or attempt == max_retries:
          raise
      wait = (2 ** attempt) + random.uniform(0, 0.5)
      print(f"[RETRY] attempt {attempt+1} failed ({e}), retrying in {wait:.1f}s")
      await asyncio.sleep(wait)
  raise last_exception

async def get_or_create_session(runner, user_id: str, session_id: str, initial_state: dict = None) -> None:
  cache_key = f"{user_id}:{session_id}"
  if cache_key in _active_sessions:
      print(f"[DEBUG] session cached, skip: {cache_key}")
      return

  print(f"[DEBUG] create_session START: {cache_key}")
  t0 = time.perf_counter()
  try:
      result = runner.session_service.create_session(
        app_name=runner.app_name,
        user_id=user_id,
        session_id=session_id,
        state=initial_state or {},
      )
      if asyncio.iscoroutine(result):
        await result
      _active_sessions.add(cache_key)
      print(f"[DEBUG] create_session DONE: {cache_key} ({(time.perf_counter()-t0)*1000:.0f}ms)")

  except Exception as e:
    err_msg = str(e).lower()
    print(f"[DEBUG] create_session EXCEPTION ({(time.perf_counter()-t0)*1000:.0f}ms): {e}")
    if "already exists" in err_msg or "duplicate" in err_msg:
      _active_sessions.add(cache_key)
    else:
      print(f"[WARN] create_session: {e}")
      _active_sessions.add(cache_key)

async def run_with_guardrail(user_id: str, session_id: str, message: str) -> str:
    print("[DEBUG] run_with_guardrail START")
    guardrail_content = types.Content(role="user", parts=[types.Part(text=message)])

    guardrail_verdict = "SAFE"

    print("[DEBUG] before get_or_create_session (guardrail)")
    await get_or_create_session(guardrail_runner, user_id, f"guard_{session_id}")
    print("[DEBUG] after get_or_create_session (guardrail)")

    print("[DEBUG] before guardrail_runner.run_async")
    t0 = time.perf_counter()
    async for event in guardrail_runner.run_async(
      user_id=user_id,
      session_id=f"guard_{session_id}",
      new_message=guardrail_content,
    ):
      if event.usage_metadata:
        asyncio.create_task(asyncio.to_thread(
          _log_token_usage, session_id, user_id, "guardrail", "gemini-3.5-flash", event.usage_metadata
        ))
      print(f"[DEBUG] guardrail event received ({(time.perf_counter()-t0)*1000:.0f}ms)")
      if event.is_final_response() and event.content and event.content.parts:
        guardrail_verdict = event.content.parts[0].text.strip().upper()
    print(f"[DEBUG] guardrail_runner.run_async DONE ({(time.perf_counter()-t0)*1000:.0f}ms), verdict={guardrail_verdict}")

    if "UNSAFE" in guardrail_verdict:
      return "Maaf, saya hanya bisa membantu pertanyaan seputar PMB ISTTS ya! 😊"

    pmb_content = types.Content(role="user", parts=[types.Part(text=message)])

    print("[DEBUG] before get_or_create_session (pmb)")
    await get_or_create_session(pmb_runner, user_id, session_id)
    print("[DEBUG] after get_or_create_session (pmb)")

    agent_reply = ""
    print("[DEBUG] before pmb_runner.run_async")
    t1 = time.perf_counter()
    async for event in pmb_runner.run_async(
      user_id=user_id,
      session_id=session_id,
      new_message=pmb_content,
    ):
      if event.usage_metadata:
        asyncio.create_task(asyncio.to_thread(
          _log_token_usage, session_id, user_id, "pmb", "gemini-3.5-flash", event.usage_metadata
        ))
      print(f"[DEBUG] pmb event received ({(time.perf_counter()-t1)*1000:.0f}ms)")
      if event.is_final_response() and event.content and event.content.parts:
        text = event.content.parts[0].text.strip()
        if text:
          agent_reply = text
    print(f"[DEBUG] pmb_runner.run_async DONE ({(time.perf_counter()-t1)*1000:.0f}ms)")

    if agent_reply:
      return agent_reply

    return "Maaf Kak, informasi tersebut belum tersedia. Silakan cek di pmb.istts.ac.id ya! 😊"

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

    active_user_id = str(user_id) if user_id else str(guest_uuid)

    needs_profile = False
    if user_id:
        user = db.query(User).filter(User.user_id == user_id).first()
        if user and (not user.phone or not user.city or not user.origin_institution):
            needs_profile = True

    if needs_profile:
        enrichment_msg = (
            f"[SYSTEM: Ini adalah sesi chat pertama user ini. "
            f"User belum mengisi data profil (phone, kota, asal institusi). "
            f"user_id={user_id}]\n\n{request.message}"
        )
    else:
        enrichment_msg = request.message

    if user_id:
        await get_or_create_session(
            pmb_runner,
            active_user_id,
            session_id,
            initial_state={"user_id": str(user_id)},
        )
    try:
        t_agent = time.perf_counter()

        async with _concurrency_limiter:
            async with asyncio.timeout(45):
                agent_reply = await _run_with_retry(
                    lambda: run_with_guardrail(
                        user_id=active_user_id,
                        session_id=session_id,
                        message=enrichment_msg,
                    )
                )

        print(f"[TIMER] agent_total: {(time.perf_counter() - t_agent)*1000:.0f}ms")

    except asyncio.TimeoutError:
        print("[ERROR] Agent response timeout 30 sec")
        _active_sessions.discard(f"{active_user_id}:{session_id}")
        _active_sessions.discard(f"{active_user_id}:guard_{session_id}")
        agent_reply = (
            "Maaf, permintaan memakan waktu terlalu lama. "
            "Coba tanyakan dengan lebih spesifik ya! 😊"
        )

    except Exception as e:
        err_msg = str(e)
        print(f"[ERROR] agent run: {err_msg}")
        _active_sessions.discard(f"{active_user_id}:{session_id}")
        _active_sessions.discard(f"{active_user_id}:guard_{session_id}")
        if "429" in err_msg or "resource_exhausted" in err_msg.lower():
            agent_reply = (
                "Maaf, sistem sedang dalam kapasitas tinggi. "
                "Silakan coba beberapa saat lagi ya! 😊"
            )
        else:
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
    )

    db.add(model_msg)
    chat_session.total_messages += 1
    chat_session.last_message_at = get_wib_now()
    db.commit()

    print(f"[TIMER] total_request: {duration_ms}ms")

    return {
        "reply": agent_reply,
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
