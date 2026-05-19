import os
import fitz  
from google import genai
from google.genai import types
from app.db.models import Document
from app.db.supabase import supabase
from app.db.session import SessionLocal
import traceback

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if GOOGLE_API_KEY:
	client = genai.Client(api_key=GOOGLE_API_KEY)
else:
	print("WARNING: GOOGLE_API_KEY isn't set in .env")
	client = None

def native_chunking(text: str, chunk_size: int = 1000, overlap: int = 200):
	# fixed sized chunking, simple chunking method to split text into chunks of a specified size with some overlap
	chunks = []
	start = 0
	text_len = len(text)
	
	while start < text_len:
		end = start + chunk_size
		chunks.append(text[start:end])
		start += (chunk_size - overlap) 
	return chunks

async def process_data_ingestion(doc_id: int, file_content: bytes, doc_type: str):
	db = SessionLocal()

	try:
		print(f"[Ingestion] Processing started for Document ID: {doc_id}")

		# --- Text Extraction ---
		page_chunks = []
		if doc_type == "application/pdf":
			doc = fitz.open(stream=file_content, filetype="pdf")
			
			for page_num, page in enumerate(doc, start=1):
				page_text = page.get_text()
				if not page_text.strip():
					continue
				
				chunks = native_chunking(page_text)
				
				for chunk in chunks:
					page_chunks.append({
						"text": chunk,
						"page": page_num  
					})

		else:
			text_content = file_content.decode("utf-8")
			chunks_txt = native_chunking(text_content)
			for chunk in chunks_txt:
				page_chunks.append({
					"text": chunk,
					"page": 1
				})

		# --- Embedding process with Gemini ---
		records_to_insert = []
	
		for index, item in enumerate(page_chunks):
			# change text to embedding vector using Gemini API
			response = client.models.embed_content(
				model="gemini-embedding-2",
				contents=item["text"],
				config=types.EmbedContentConfig(task_type="RETRIEVAL_DOCUMENT")
			)
			metadata_payload = {
				"page_number": item["page"]
			}
			
			records_to_insert.append({
				"doc_id": doc_id,
				"chunk_text": item["text"],
				"chunk_order": index + 1,
				"embedding": response.embeddings[0].values,
				"chunk_metadata": metadata_payload
			})

		# --- Storage to Supabase ---
		if records_to_insert:
			supabase.table("document_chunks").insert(records_to_insert).execute()
			print(f"[Ingestion] {len(records_to_insert)} vectors successfully ingested into Supabase")

		# --- Update Document Status ---
		db_doc = db.query(Document).filter(Document.doc_id == doc_id).first()
		if db_doc:
			db_doc.processing_status = "completed"
			db_doc.chunk_count = len(records_to_insert)
			db.commit()
			print(f"[Ingestion] Success! Document ID {doc_id} status updated to completed")

	except Exception as e:
		print(f"[Ingestion] ERROR on document {doc_id}: {str(e)}")

		traceback.print_exc()

		db.rollback()

		db_doc = db.query(Document).filter(Document.doc_id == doc_id).first()
		if db_doc:
			db_doc.processing_status = "failed"
			db.commit()

	finally:
		db.close()