from pydantic import BaseModel, EmailStr
from typing import Optional

class UserRegisterRequest(BaseModel):
  full_name: str  
  email: EmailStr
  username: str
  password: str
  confirm_password: str

class GoogleAuthRequest(BaseModel):
  token: str

class TokenResponse(BaseModel):
  access_token: str
  token_type: str = "bearer"
  role: int
  user_id: int
  name: str
  email: Optional[str] = None
  avatar_url: Optional[str] = None
