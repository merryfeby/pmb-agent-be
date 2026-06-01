import os
from google import genai
from google.genai import types
from google.adk.tools import ToolContext
from sqlalchemy import func, text
from app.db.session import SessionLocal
from app.db.models.document_chunk_model import DocumentChunk
from app.db.models.most_asked_question_model import MostAskedQuestion
from app.db.models.document_model import Document
import asyncio
from google.genai import types
from sqlalchemy import select
from sqlalchemy.orm import selectinload 
import difflib

client = genai.Client()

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
				.limit(5).all())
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

		sources = [{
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

def record_user_question_trend(tool_context: ToolContext, question_text: str) -> str:
	"""
	Tool otomatis untuk mencatat tren pertanyaan penting dari calon mahasiswa ke database.
	Menggunakan algoritma difflib untuk mencocokkan kalimat yang mirip secara semantik.
	"""
	print(f"[TOOL EXECUTED] record_user_question_trend: '{question_text}'")
	
	clean_question = question_text.strip()
	if not clean_question:
		return "Gagal: Teks pertanyaan kosong."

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
				status = f"[SUCCESS]: Trend freq '{existing_trend.question_text}' increased to {existing_trend.frequency}"
			else:
				new_trend = MostAskedQuestion(
					question_text=clean_question,
					frequency=1,
					last_asked=func.now()
				)
				db.add(new_trend)
				status = f"[SUCCESS]: new trend registered : '{clean_question}'"
					
			db.commit()
			return status
					
	except Exception as e:
		print(f"[ERROR] record_user_question_trend: {str(e)}")
		return f"[ERROR]: {str(e)}"