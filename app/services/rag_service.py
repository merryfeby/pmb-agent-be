import os
import fitz  # PyMuPDF
import google.generativeai as genai
from app.db.supabase import supabase

# Setup API Key Gemini
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if GOOGLE_API_KEY:
    genai.configure(api_key=GOOGLE_API_KEY)
else:
    print("WARNING: GOOGLE_API_KEY belum diset di .env")

def native_chunking(text: str, chunk_size: int = 1000, overlap: int = 200):
    """Pemotong teks manual"""
    chunks = []
    start = 0
    text_len = len(text)
    
    while start < text_len:
        end = start + chunk_size
        chunks.append(text[start:end])
        start += (chunk_size - overlap) 
        
    return chunks

async def process_rag_pipeline(doc_id: int, file_content: bytes, doc_type: str):
    try:
        print(f"Mulai ekstraksi dan embedding (Supabase Vector) untuk Dokumen ID: {doc_id}...")

        # --- A. Ekstraksi Teks ---
        extracted_text = ""
        if doc_type == "application/pdf":
            doc = fitz.open(stream=file_content, filetype="pdf")
            for page in doc:
                extracted_text += page.get_text()
        elif doc_type == "text/plain":
            extracted_text = file_content.decode("utf-8")
        else:
            print("Format tidak didukung untuk ekstraksi teks.")
            return

        if not extracted_text.strip():
            print("Teks kosong, proses dihentikan.")
            return

        # --- B. Chunking Manual ---
        chunks = native_chunking(extracted_text)
        print(f"Teks berhasil dipotong menjadi {len(chunks)} bagian.")

        # --- C. Embedding dengan Gemini & Siapkan Data untuk Supabase ---
        records_to_insert = []
        
        for chunk in chunks:
            # Panggil API Gemini untuk mengubah teks jadi angka (vektor 768 dimensi)
            result = genai.embed_content(
                model="models/embedding-001",
                content=chunk,
                task_type="retrieval_document"
            )
            embedding_vector = result['embedding']

            # Siapkan baris data untuk dimasukkan ke Supabase
            records_to_insert.append({
                "doc_id": doc_id,
                "chunk_content": chunk,
                "embedding": embedding_vector
            })

        # --- D. Insert ke Supabase Vector Table ---
        # Asumsi kamu punya tabel bernama 'document_embeddings' di Supabase
        if records_to_insert:
            response = supabase.table("document_embeddings").insert(records_to_insert).execute()
            print(f"Selesai! {len(records_to_insert)} vektor berhasil masuk ke Supabase.")

    except Exception as e:
        print(f"Gagal memproses RAG untuk dokumen {doc_id}: {str(e)}")