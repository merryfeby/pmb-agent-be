from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.api.routes import auth_router, dashboard_router, document_router

app = FastAPI(title="Agent PMB ISTTS API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"], 
    allow_credentials=False,
    allow_methods=["*"], 
    allow_headers=["*"], 
)

app.include_router(auth_router.router)
app.include_router(document_router.router)
app.include_router(dashboard_router.router)

@app.get("/")
def read_root():
    return {"message": "Selamat datang di Backend AI Agent PMB ISTTS"}

