from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate

llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.7)

prompt = PromptTemplate.from_template("""
Kamu adalah expert dalam membuat test case untuk RAG Agent.
Buatkan {num} pertanyaan yang beragam untuk domain: {domain}.

Domain pengetahuan: {context}

Aturan:
- Variasikan tingkat kesulitan (mudah, sedang, sulit)
- Beberapa pertanyaan butuh tool, beberapa hanya RAG
- Gunakan bahasa Indonesia yang natural
- Jangan terlalu mirip satu sama lain

Output dalam format JSON array.
""")

# Contoh generate
response = llm.invoke(prompt.format(
    num=15,
    domain="Keuangan dan Saham Indonesia",
    context="Dokumen tentang IDX, saham, reksadana, obligasi, dll"
))