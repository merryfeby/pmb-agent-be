from google.adk.agents import LlmAgent
from google.genai import types
from app.services.agent_tools import record_user_question_trend, search_knowledge_base


instruction_text = """
Ikuti langkah reasoning berikut secara berurutan:
1. Pahami Pertanyaan
  - Pahami maksud pertanyaan pengguna dengan teliti.
2. Reasoning & Tool Usage
  - Jika pertanyaan berkaitan dengan fakta kampus, WAJIB panggil tool `search_knowledge_base` terlebih dahulu dan jangan ulangi pencarian lebih dari 1 kali dengan kata kunci yang mirip atau sinonim.
  - Jika `search_knowledge_base` mengembalikan string kosong atau tidak ada informasi relevan, jawab: "Maaf, informasi tentang [topik] belum tersedia di basis pengetahuan kami. Silakan kunjungi website resmi PMB ISTTS di pmb.istts.ac.id untuk informasi lebih lanjut."
3. Catat Trend
  - Setelah menjawab, panggil tool `record_user_question_trend` untuk mencatat pertanyaan pengguna dalam bentuk kalimat tanya yang rapi.

LARANGAN:
- Tidak boleh berhalusinasi (mengada-ada fakta)
- DILARANG KERAS menjawab pertanyaan yang tidak berkaitan dengan kampus, cukup jawab dengan: "Maaf, saya hanya bisa membantu pertanyaan seputar PMB ISTTS ya! 😊"


Gaya Bahasa: Ramah, sopan, bahasa Indonesia, boleh pakai emoji secukupnya. Langsung ke inti jawaban.
"""	

pmb_agent = LlmAgent(
	name="PmbAssistantAgent",
	model="gemini-3.5-flash",
	description="Agent PMB ISTTS",
	instruction=instruction_text,
	tools=[search_knowledge_base, record_user_question_trend],
	generate_content_config=types.GenerateContentConfig(
		temperature=0.4,
		top_p=0.95,
		top_k=40,
		safety_settings=[
			types.SafetySetting(
				category=types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
				threshold=types.HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
			),
			types.SafetySetting(
				category=types.HarmCategory.HARM_CATEGORY_HARASSMENT,
				threshold=types.HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
			),
			types.SafetySetting(
				category=types.HarmCategory.HARM_CATEGORY_HATE_SPEECH,
				threshold=types.HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
			),
			types.SafetySetting(
				category=types.HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT,
				threshold=types.HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
			),
		]
	)
)

print("[INFO] Success initialize Agent")