from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import User
from app.schemas.auth import (
    AdminLoginRequest, UserLoginRequest, UserRegisterRequest, 
    GoogleAuthRequest, TokenResponse
)
from app.core.security import verify_password, get_password_hash, create_access_token, verify_google_token
router = APIRouter(prefix="/api/auth", tags=["Authentication"])

# --- LOGIN ADMIN ---
@router.post("/admin/login", response_model=TokenResponse)
def admin_login(data: AdminLoginRequest, db: Session = Depends(get_db)):
  user = db.query(User).filter(User.username == data.username).first()

  if not user or not verify_password(data.password, user.password):
    raise HTTPException(status_code=401, detail="Username atau Password salah")

  if user.role != 1:
    raise HTTPException(status_code=403, detail="Akses ditolak. Anda bukan Admin!")

  access_token = create_access_token(data={"sub": str(user.user_id), "role": user.role})
  return {
    "access_token": access_token, 
    "token_type": "bearer", 
    "role": user.role, 
    "user_id": user.user_id, 
    "name": user.name
  }

# --- LOGIN USER ---
@router.post("/user/login", response_model=TokenResponse)
def user_login(data: UserLoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()

    if not user or not verify_password(data.password, user.password):
      raise HTTPException(status_code=401, detail="Email atau password salah")

    if user.role != 2:
      raise HTTPException(status_code=403, detail="Silakan login melalui portal Admin.")

    access_token = create_access_token(data={"sub": str(user.user_id), "role": user.role})
    return {
      "access_token": access_token, 
      "token_type": "bearer", 
      "role": user.role, 
      "user_id": user.user_id, 
      "name": user.name
    }
# --- REGISTER USER (MANUAL) ---
@router.post("/user/register")
def user_register(data: UserRegisterRequest, db: Session = Depends(get_db)):
    if data.password != data.confirm_password:
        raise HTTPException(status_code=400, detail="Password tidak cocok")

    existing_email = db.query(User).filter(User.email == data.email).first()
    if existing_email:
        raise HTTPException(status_code=400, detail="Email sudah terdaftar")

    new_user = User(
        name=data.full_name,
        email=data.email,
        username=data.username, 
        password=get_password_hash(data.password),
        role=2
    )
    db.add(new_user)
    db.commit()

    return {"message": "Registrasi berhasil, silakan login."}


@router.post("/user/auth/google", response_model=TokenResponse)
def google_auth(data: GoogleAuthRequest, db: Session = Depends(get_db)):
    google_user = verify_google_token(data.token)
    if not google_user:
        raise HTTPException(status_code=401, detail="Token Google tidak valid")

    email = google_user.get("email")
    name = google_user.get("name")
    

    user = db.query(User).filter(User.email == email).first()

    if not user:
        user = User(
            name=name,
            email=email,
            password="", 
            role=2,
            email_verified=True
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    if user.role != 2:
        raise HTTPException(status_code=403, detail="Akun Admin tidak bisa login di portal User.")

    access_token = create_access_token(data={"sub": str(user.user_id), "role": user.role})
    return {
        "access_token": access_token, 
        "token_type": "bearer", 
        "role": user.role, 
        "user_id": user.user_id, 
        "name": user.name
    }