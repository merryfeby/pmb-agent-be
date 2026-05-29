import uuid
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import Document, User, DocumentActivationHistory
from app.api.deps import get_current_admin
from app.db.supabase import supabase
from app.core.config import settings
from typing import Optional
from app.schemas.document import DocumentResponse, DocumentListResponse, DocumentDetailResponse, DocumentUpdateRequest
from app.services.ingestion_service import process_data_ingestion
from app.utils.helpers import byte_formatter, get_wib_now
from datetime import datetime

router = APIRouter(prefix="/api/admin/users", tags=["Users"])