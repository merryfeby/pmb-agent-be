import chromadb
import google.generativeai as genai
from app.core.config import CHROMA_DB_PATH, GEMINI_API_KEY

genai.configure(api_key=GEMINI_API_KEY)
agent_model = genai.GenerativeModel('gemini-2.5-flash')

chroma_client = chromadb.PersistentClient(path=CHROMA_DB_PATH)
vector_collection = chroma_client.get_or_create_collection(name="pmb_knowledge")

def get_agent_response(question: str) -> str:
    # question_embedding = agent_model.embed_content(question)

    results = vector_collection.query(
      query_texts=[question],
      n_results=3
    )

    retrieved_context = ""
    if results.get('documents') and len(results['documents']) > 0 and results['documents'][0]:
      retrieved_context = "\n".join(results['documents'][0])
      system_prompt = f"""
      Kamu adalah Intelligent Agent Customer Service untuk Penerimaan Mahasiswa Baru (PMB) di Institut Sains dan Teknologi Terpadu Surabaya (ISTTS).
      Tugasmu adalah menjawab pertanyaan calon mahasiswa dengan ramah, jelas, dan profesional.
      
      ATURAN PENTING:
      1. Jawab HANYA berdasarkan informasi pada 'Konteks Dokumen' di bawah ini.
      2. Jika jawabannya tidak ada di 'Konteks Dokumen', katakan "Mohon maaf, informasi tersebut belum tersedia di database saya saat ini. Silakan hubungi admin PMB."
      3. Jangan mengarang informasi.
      
      Konteks Dokumen:
      {retrieved_context}
      
      Pertanyaan Calon Mahasiswa:
      {question}
      """
    
      response = agent_model.generate_content(system_prompt)
      return response.text
    else:
      return "Maaf, saya tidak memiliki informasi yang cukup untuk menjawab pertanyaan Anda."
  