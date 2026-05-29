import os
import fitz
import io
import docx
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
    page_chunks = []
    
    if doc_type == "application/pdf":
      doc = fitz.open(stream=file_content, filetype="pdf")
      for page_num, page in enumerate(doc, start=1):
        page_text = page.get_text()
        
        if not page_text.strip():
          print(f"[Ingestion] Halaman {page_num} kosong/scan, menggunakan OCR...")
          pix = page.get_pixmap()
          img_bytes = pix.tobytes("jpeg")
          
          try:
            response_ocr = client.models.generate_content(
              model="gemini-3.5-flash",
              contents=[
                types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"),
                "Ekstrak seluruh teks berserta angka yang ada di dalam gambar ini secara akurat. Jangan memberikan penjelasan, komentar, atau intro apa pun. Langsung berikan teks hasil ekstraksinya saja"
              ]
            )
            page_text = response_ocr.text
          except Exception as e:
            print(f"[Ingestion] OCR gagal pada halaman {page_num}: {e}")
            continue

        if not page_text or not page_text.strip(): 
          continue
        
        chunks = native_chunking(page_text)
        for chunk in chunks:
          page_chunks.append({"text": chunk, "page": page_num})

    elif doc_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document" or doc_type == "docx" or doc_type == "doc":
      doc = docx.Document(io.BytesIO(file_content))
      text_elements = [para.text for para in doc.paragraphs if para.text.strip()]
      
      for table in doc.tables:
        for row in table.rows:
          for cell in row.cells:
            if cell.text.strip():
              text_elements.append(cell.text.strip())
              
      full_text = "\n".join(text_elements)

      if full_text.strip():
        chunks = native_chunking(full_text)
        for index, chunk in enumerate(chunks):
          estimated_page = (index // 3) + 1 
          page_chunks.append({"text": chunk, "page": estimated_page})

    elif doc_type.startswith("image/"):
      print(f"[Ingestion] Mengirim gambar Dokumen ID {doc_id} ke Gemini untuk Vision OCR...")
      response_ocr = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=[
          types.Part.from_bytes(data=file_content, mime_type=doc_type),
          "Ekstrak seluruh teks berserta angka yang ada di dalam gambar ini secara akurat. Jangan memberikan penjelasan, komentar, atau intro apa pun. Langsung berikan teks hasil ekstraksinya saja"
        ]
      )
      
      full_text = response_ocr.text
      if full_text and full_text.strip():
        chunks = native_chunking(full_text)
        for chunk in chunks:
          page_chunks.append({"text": chunk, "page": 1})

    elif doc_type == "text/plain" or doc_type == "txt":     
      text_content = ""
      try:
        text_content = file_content.decode("utf-8")
      except UnicodeDecodeError:
        try:
          text_content = file_content.decode("utf-16")
        except UnicodeDecodeError:
          text_content = file_content.decode("utf-8", errors="ignore")
              
      if text_content.strip():
        chunks_txt = native_chunking(text_content)
        for chunk in chunks_txt:
          page_chunks.append({"text": chunk, "page": 1})

    else:
      raise ValueError(f"Format file '{doc_type}' tidak dapat diproses (Tidak didukung).")

    if not page_chunks:
      raise ValueError("Dokumen berhasil diproses, namun tidak ada teks yang berhasil diekstrak (Kosong).")

    records_to_insert = []
    
    for index, item in enumerate(page_chunks):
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

    if records_to_insert:
      BATCH_SIZE = 25
      total_records = len(records_to_insert)
      for i in range(0, total_records, BATCH_SIZE):
        batch = records_to_insert[i:i + BATCH_SIZE]
        supabase.table("document_chunks").insert(batch).execute()
          
      print(f"[Ingestion] {total_records} vectors successfully ingested into Supabase")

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