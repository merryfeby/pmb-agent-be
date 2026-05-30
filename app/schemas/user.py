from pydantic import BaseModel

class UserResponse(BaseModel):
  id: int
  name: str
  username: str
  email: str
  type: str
  status: str

  class Config:
    from_attributes = True