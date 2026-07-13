from google import genai
from google.genai import types
from google.adk.tools import ToolContext
from sqlalchemy import func, text
from sqlalchemy.orm import selectinload
from app.db.session import SessionLocal
from app.db.models import DocumentChunk, MostAskedQuestion, Document, User, TokenUsageLog

import asyncio
import difflib

client = genai.Client()

def _log_embedding_usage(token_count: int) -> None:
  try:
    with SessionLocal() as db:
      log_entry = TokenUsageLog(
        session_id="embedding",
        user_id=None,
        agent_name="embedding",
        model_name="gemini-embedding-2",
        prompt_tokens=token_count,
        candidates_tokens=0,
        total_tokens=token_count,
      )
      db.add(log_entry)
      db.commit()
  except Exception as e:
    print(f"[ERROR] _log_embedding_usage: {e}")


async def search_knowledge_base(tool_context: ToolContext, queries: list[str]) -> str:
  """
  Mencari dokumen panduan PMB ISTTS berdasarkan SATU ATAU LEBIH query sekaligus.
  Selalu kirim semua keyword yang relevan dalam satu panggilan.

  Args:
    queries: List kata kunci. Contoh: ["rektor istts", "profil pimpinan", "struktur organisasi"]
  """
  print(f"[TOOL EXECUTED] Search: {queries}")

  async def _search_one(query: str):
    loop = asyncio.get_event_loop()
    response = await loop.run_in_executor(
      None,
      lambda: client.models.embed_content(
        model="gemini-embedding-2",
        contents=query,
        config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY"),
      ),
    )
    query_vector = response.embeddings[0].values

    async def _track_embedding_tokens():
      try:
        count_response = await loop.run_in_executor(
          None,
          lambda: client.models.count_tokens(model="gemini-embedding-2", contents=query),
        )
        await asyncio.to_thread(_log_embedding_usage, count_response.total_tokens)
      except Exception as e:
        print(f"[ERROR] track embedding tokens: {e}")

    asyncio.create_task(_track_embedding_tokens())

    def _db_query():
      with SessionLocal() as db:
        embedding_str = "[" + ",".join(str(v) for v in query_vector) + "]"
        return (
          db.query(DocumentChunk)
          .join(DocumentChunk.document)
          .filter(
            Document.status == 1,
            Document.deleted_at.is_(None)
          )
          .options(selectinload(DocumentChunk.document))
          .order_by(text("embedding::halfvec(3072) <=> CAST(:vec AS halfvec(3072))").bindparams(vec=embedding_str))
          .limit(5).all()
        )
    return await loop.run_in_executor(None, _db_query)

  try:
    all_results = await asyncio.gather(*[_search_one(q) for q in queries])

    seen_ids = set()
    unique_chunks = []
    for chunks in all_results:
      for chunk in chunks:
        if chunk.chunk_id not in seen_ids:
          seen_ids.add(chunk.chunk_id)
          unique_chunks.append(chunk)

    if not unique_chunks:
      return "Tidak ditemukan informasi relevan di basis pengetahuan internal kampus."

    sources = [
      {
        "doc_id": c.doc_id,
        "title": c.document.title if c.document else "Dokumen PMB",
        "chunk_id": c.chunk_id,
      }
      for c in unique_chunks
    ]
    current = tool_context.state.get("retrieved_sources") or []
    tool_context.state["retrieved_sources"] = current + sources

    return "\n\n---\n\n".join(c.chunk_text for c in unique_chunks)

  except Exception as e:
    print(f"[ERROR] search_knowledge_base: {e}")
    return "Failed to retrieve information from knowledge base"


def record_question_trend(question_text: str) -> None:
  """
  Tool otomatis untuk mencatat tren pertanyaan penting dari calon mahasiswa ke database.
  Menggunakan algoritma difflib untuk mencocokkan kalimat yang mirip secara semantik.
  """
  print(f"[CALLBACK EXECUTED] record_question_trend: '{question_text}'")

  clean_question = question_text.strip()
  if not clean_question:
    return

  try:
    with SessionLocal() as db:
      all_existing_trends = db.query(MostAskedQuestion).all()
      existing_trend = None

      for trend in all_existing_trends:
        similarity = difflib.SequenceMatcher(
          None,
          trend.question_text.lower(),
          clean_question.lower()
        ).ratio()

        if similarity >= 0.75:
          existing_trend = trend
          break

      if existing_trend:
        existing_trend.frequency += 1
        existing_trend.last_asked = func.now()
        status = "Success Update Data"
      else:
        new_trend = MostAskedQuestion(
          question_text=clean_question,
          frequency=1,
          last_asked=func.now()
        )
        db.add(new_trend)
        status = "Success Register New Data"

      db.commit()
      return status

  except Exception as e:
    print(f"[ERROR] record_question_trend: {str(e)}")
    return f"[ERROR]: {str(e)}"


def save_user_profile(
  tool_context: ToolContext,
  phone: str = None,
  city: str = None,
  origin_institution: str = None,
) -> str:
  """
  Simpan data profil pengguna yang sudah login ketika mereka menyebutkan
  nomor HP/WA, kota asal, atau asal sekolah/institusi dalam percakapan.

  Args:
    phone: Nomor HP atau WhatsApp (opsional)
    city: Kota asal pengguna (opsional)
    origin_institution: Asal sekolah, universitas, atau institusi (opsional)
  """
  print(f"[TOOL EXECUTED] save_user_profile: phone={phone}, city={city}, origin={origin_institution}")

  user_id_str = tool_context.state.get("user_id")
  if not user_id_str:
    print("[WARN] save_user_profile: no user_id in context")
    return "Failed to save profile"

  try:
    with SessionLocal() as db:
      user = db.query(User).filter(User.user_id == int(user_id_str)).first()
      if not user:
        return "User not found"

      if phone:
        user.phone = phone
      if city:
        user.city = city
      if origin_institution:
        user.origin_institution = origin_institution

      db.commit()
      print(f"[TOOL] user profile updated: user_id={user_id_str}")
      return "Successfully saved user profile"

  except Exception as e:
    print(f"[ERROR] save_user_profile: {e}")
    return "Failed to save profile"