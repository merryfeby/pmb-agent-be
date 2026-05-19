import os
import google.generativeai as genai
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# Setup API Key
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
genai.configure(api_key=GOOGLE_API_KEY)

print("Mencari model Embedding yang tersedia untuk API Key ini...")
for m in genai.list_models():
    if 'embedContent' in m.supported_generation_methods:
        print(f"✅ Ditemukan: {m.name}")