from pydantic import BaseModel
from typing import List

class QuestionResponse(BaseModel):
	id: int
	question: str
	count: int
	last_asked: str

class UpdateLogResponse(BaseModel):
	id: int
	type: str  
	message: str
	time: str
	admin_name: str

class UploadLogResponse(BaseModel):
	id: int
	title: str
	type: str
	file_size: str
	admin_name: str
	uploaded_at: str