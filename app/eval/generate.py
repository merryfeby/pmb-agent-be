import json
import os
from app.db.session import SessionLocal
from app.db.models.document_chunk_model import DocumentChunk
from app.db.models.document_model import Document
from sqlalchemy.orm import selectinload
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

# Setup LLM
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",   # cepat dan murah
    temperature=0.7
)

def get_all_chunks_text():
    """Ambil semua teks dari database"""
    with SessionLocal() as db:
        chunks = (
            db.query(DocumentChunk)
            .join(DocumentChunk.document)
            .filter(Document.status == 1, Document.deleted_at.is_(None))
            .options(selectinload(DocumentChunk.document))
            .all()
        )
        
        documents_text = []
        for chunk in chunks:
            text = getattr(chunk, 'content', '') or getattr(chunk, 'text', '')
            title = getattr(chunk.document, 'title', 'Untitled')
            if text.strip():
                documents_text.append(f"Document: {title}\n{text}\n---")
        
        return "\n".join(documents_text[:15000])  # batasi biar tidak terlalu panjang

def generate_testset():
    print("🔄 Mengambil data dari database...")
    context = get_all_chunks_text()
    print(f"✅ Total teks yang diambil: {len(context)} karakter")

    prompt = ChatPromptTemplate.from_template("""
Kamu adalah expert pembuat test case untuk RAG Agent di bidang PMB ISTTS.

Buatkan **30 pertanyaan** yang beragam dalam bahasa Indonesia.

Context yang tersedia:
{context}

Buat pertanyaan yang mencakup:
- Pertanyaan sederhana (factual)
- Pertanyaan yang butuh tool (jika relevan)

Output **hanya** dalam format JSON array seperti ini:
[
  {{"question": "Pertanyaan 1?"}},
  {{"question": "Pertanyaan 2?"}}
]

Jangan tambahkan penjelasan apapun di luar JSON.
""")

    print("🚀 Sedang generate 30 test cases...")
    response = llm.invoke(prompt.format(context=context[:30000]))  # batasi context

    try:
        questions = json.loads(response.content)
        
        # Simpan ke JSON
        output = {
            "version": "v1",
            "created_date": "2026-05-28",
            "total_cases": len(questions),
            "test_cases": []
        }
        
        for i, q in enumerate(questions, 1):
            output["test_cases"].append({
                "id": f"tc_{i:03d}",
                "question": q.get("question", ""),
                "answer": "",
                "contexts": [],
                "ground_truth": "",
                "metadata": {
                    "category": q.get("category", "general"),
                    "difficulty": "medium"
                }
            })
        
        with open("testset_pmb_istts_v1.json", "w", encoding="utf-8") as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
            
        print(f"🎉 Berhasil! {len(questions)} pertanyaan disimpan ke 'testset_pmb_istts_v1.json'")
        
    except Exception as e:
        print("❌ Gagal parse JSON. Simpan raw response:")
        with open("raw_response.txt", "w", encoding="utf-8") as f:
            f.write(response.content)
        print(e)

if __name__ == "__main__":
    generate_testset()