from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.db.session import get_db
from app.db.models import User
from app.schemas.user import UserResponse

router = APIRouter(prefix="/api/admin/users", tags=["Users"])

@router.get("/", response_model=List[UserResponse])
def get_all_users(db: Session = Depends(get_db)):
  users_query = db.query(User).filter(
    User.role == 2,
    User.deleted_at.is_(None)
  ).order_by(
    User.created_at.desc()
  ).all()
  
  result = []
  for user in users_query:
    result.append({
      "id": user.user_id,
      "name": user.name or "No Name",
      "username": user.username or "No Name",
      "email": user.email,
      "type": "Registered",
      "status": "Active" if user.status == 1 else "Suspended"
    })
      
  return result

@router.patch("/{user_id}/status")
def toggle_user_status(user_id: int, db: Session = Depends(get_db)):
  user = db.query(User).filter(
    User.user_id == user_id, 
    User.deleted_at.is_(None)
  ).first()
  
  if not user:
    raise HTTPException(
      status_code=status.HTTP_404_NOT_FOUND, 
      detail="User not found"
    )
  
  user.status = 0 if user.status == 1 else 1
  
  db.commit()
  db.refresh(user)
  
  new_status = "Active" if user.status == 1 else "Suspended"
  
  return {
    "message": "User status updated successfully", 
    "new_status": new_status
  }