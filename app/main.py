from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.api.routes import auth_router

app = FastAPI(title="Agent PMB ISTTS API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"], 
    allow_credentials=True,
    allow_methods=["*"], 
    allow_headers=["*"], 
)

app.include_router(auth_router.router)

@app.get("/")
def read_root():
    return {"message": "Selamat datang di Backend AI Agent PMB ISTTS"}

# # Rute untuk mengetes koneksi database
# @app.get("/test-db")
# def test_database_connection(db: Session = Depends(get_db)):
#     try:
#         # Mencoba menjalankan query simple ke PostgreSQL
#         result = db.execute(text("SELECT 1")).scalar()
#         if result == 1:
#             return {"status": "success", "message": "Berhasil terhubung ke Supabase PostgreSQL!"}
#     except Exception as e:
#         return {"status": "error", "message": f"Gagal terhubung: {str(e)}"}