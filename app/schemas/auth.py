from pydantic import BaseModel, EmailStr
from typing import Optional

class AdminLoginRequest(BaseModel):
  username: str  
  password: str

class UserLoginRequest(BaseModel):
  email: EmailStr 
  password: str

class UserRegisterRequest(BaseModel):
  full_name: str  
  email: EmailStr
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