from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import User
from fastapi.security import OAuth2PasswordRequestForm
from app.schemas.auth import (UserRegisterRequest, GoogleAuthRequest, TokenResponse)
from app.core.security import verify_password, get_password_hash, create_access_token, verify_google_token
from app.utils.helpers import get_wib_now

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

@router.post("/admin/login", response_model=TokenResponse)
def admin_login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
      
	user = db.query(User).filter(User.username == form_data.username).first()
	if not user or not verify_password(form_data.password, user.password):
		raise HTTPException(status_code=401, detail="Invalid email or password")
	if user.role != 1:
		raise HTTPException(status_code=403, detail="Access denied. Please login through the Admin portal")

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
def user_login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
      
	user = db.query(User).filter(User.email == form_data.username).first()
	if not user:
		raise HTTPException(status_code=401, detail="Invalid email or password")
	if user.status == 0:
		raise HTTPException(status_code=403, detail="Your account has been suspended")
	if user.password == "" or user.password is None:
		raise HTTPException(status_code=400, detail="Please use 'Continue with Google' to login to this account")
	if not verify_password(form_data.password, user.password):
		raise HTTPException(status_code=401, detail="Invalid email or password")
	if user.role != 2:
		raise HTTPException(status_code=403, detail="Access denied. Please login through the Admin portal.")

	access_token = create_access_token(data={"sub": str(user.user_id), "role": user.role})
	return {
		"access_token": access_token, 
		"token_type": "bearer", 
		"role": user.role, 
		"user_id": user.user_id, 
		"name": user.name,
		"email": user.email,
		"avatar_url": user.avatar_url
	}

# --- REGISTER USER (MANUAL) ---
@router.post("/user/register")
def user_register(data: UserRegisterRequest, db: Session = Depends(get_db)):

	if data.password != data.confirm_password:
		raise HTTPException(status_code=400, detail="Passwords do not match")
	existing_email = db.query(User).filter(User.email == data.email).first()
	if existing_email:
		raise HTTPException(status_code=400, detail="Email is already registered")
	existing_username = db.query(User).filter(User.username == data.username).first()
	if existing_username:
		raise HTTPException(status_code=400, detail="Username is already taken")

	new_user = User(
		name=data.full_name,
		email=data.email,
		username=data.username, 
		password=get_password_hash(data.password),
		role=2,
		created_at=get_wib_now()
	)
	db.add(new_user)
	db.commit()

	return {"message": "Registration successful. Please log in"}

# --- GOOGLE AUTH ---
@router.post("/user/auth/google", response_model=TokenResponse)
def google_auth(data: GoogleAuthRequest, db: Session = Depends(get_db)):
	google_user = verify_google_token(data.token)
	if not google_user:
		raise HTTPException(status_code=401, detail="Invalid Google token")

	email = google_user.get("email")
	name = google_user.get("name")
	avatar_url = google_user.get("picture")
	
	user = db.query(User).filter(User.email == email).first()

	if not user:
		user = User(
			name=name,
			email=email,
			password="",
			avatar_url=avatar_url,
			role=2,
			email_verified=True,
			created_at=get_wib_now()
		)
		db.add(user)
		db.commit()
		db.refresh(user)
	else :
		if user.status == 0:
			raise HTTPException(status_code=403, detail="Your account has been suspended")

	if user.role != 2:
		raise HTTPException(status_code=403, detail="Access denied. Admin accounts cannot login through the User portal")

	access_token = create_access_token(data={"sub": str(user.user_id), "role": user.role})
	return {
		"access_token": access_token, 
		"token_type": "bearer", 
		"role": user.role, 
		"user_id": user.user_id, 
		"name": user.name,
		"email": user.email,
		"avatar_url": user.avatar_url
	}