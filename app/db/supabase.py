# app/db/supabase.py
from supabase import create_client, Client
from app.core.config import settings

if not settings.SUPABASE_URL or not settings.SUPABASE_KEY:
    raise ValueError("SUPABASE_URL atau SUPABASE_KEY belum diatur di file .env")

supabase: Client = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)