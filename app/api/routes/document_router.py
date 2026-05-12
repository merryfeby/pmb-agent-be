import uuid
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import Document, User
from app.api.deps import get_current_admin

# Import client supabase dan settings yang sudah rapi
from app.db.supabase import supabase
from app.core.config import settings

router = APIRouter(prefix="/api/admin/documents", tags=["Admin Documents"])

MAX_FILE_SIZE = 10 * 1024 * 1024 # 10 MB
ALLOWED_TYPES = [
    "application/pdf", 
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
    "image/jpeg",
    "image/png",
    "image/webp"
]

@router.post("/upload")
async def upload_document(
    title: str = Form(...),
    doc_type: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin)
):
    # Validasi file...
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Tipe file tidak didukung.")

    file_content = await file.read()
    file_size = len(file_content)
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="Ukuran maksimal 10MB.")

    # Upload ke Supabase menggunakan settings yang dipanggil secara elegan
    try:
        file_extension = file.filename.split('.')[-1]
        unique_filename = f"{uuid.uuid4()}.{file_extension}"

        # Memanggil supabase client dan nama bucket dari file config
        supabase.storage.from_(settings.SUPABASE_BUCKET_NAME).upload(
            path=unique_filename,
            file=file_content,
            file_options={"content-type": file.content_type}
        )

        public_url = supabase.storage.from_(settings.SUPABASE_BUCKET_NAME).get_public_url(unique_filename)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gagal mengunggah ke Storage: {str(e)}")

    # Simpan ke PostgreSQL...
    try:
        new_doc = Document(
            title=title,
            type=doc_type,
            file_path=public_url,
            file_size=file_size,
            uploaded_by=current_admin.user_id,
            status=1,
            processing_status="pending"
        )
        db.add(new_doc)
        db.commit()
        db.refresh(new_doc)

        return {
            "message": "Dokumen berhasil diunggah",
            "doc_id": new_doc.doc_id,
            "file_path": new_doc.file_path
        }
    except Exception as e:
        db.rollback()
        supabase.storage.from_(settings.SUPABASE_BUCKET_NAME).remove([unique_filename])
        raise HTTPException(status_code=500, detail=f"Gagal menyimpan ke database: {str(e)}")