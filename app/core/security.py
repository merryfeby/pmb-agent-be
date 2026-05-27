from datetime import datetime, timedelta
from passlib.context import CryptContext
from google.auth.transport import requests
import requests
from jose import jwt,JWTError
import os

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain_password, hashed_password):
  return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
  return pwd_context.hash(password)

def create_access_token(data: dict):
  to_encode = data.copy()
  expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
  to_encode.update({"exp": expire})
  encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
  return encoded_jwt

def verify_google_token(token: str):
  try:
    response = requests.get(
      "https://www.googleapis.com/oauth2/v3/userinfo",
      headers={"Authorization": f"Bearer {token}"}
    )
    if response.status_code != 200:
      print(f"[Google Auth Error] Invalid Token. Response: {response.text}")
      return None
    user_info = response.json()
    return {
      "email": user_info.get("email"),  
      "name": user_info.get("name"),
      "picture": user_info.get("picture")
    }
  except Exception as e:
    print(f"[Google Auth Exception] {str(e)}")
    return None

def verify_token(token: str):
  try:
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    return payload
  except JWTError as e:
    print(f"[JWT Error] {str(e)}")
    return None