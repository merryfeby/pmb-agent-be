# from fastapi import FastAPI, HTTPException
# from fastapi.middleware.cors import CORSMiddleware
# from pydantic import BaseModel
# from app.core.database import get_db_connection
# from app.services.agent.agent_service import get_agent_response

# app = FastAPI()

# app.add_middleware(
#   CORSMiddleware,
#   allow_origins=["http://localhost:3000"],
#   allow_credentials=True,
#   allow_methods=["*"],
#   allow_headers=["*"],
# )

# class ChatRequest(BaseModel):
#   user_uuid: str
#   question: str

# @app.post("/api/chat")
# async def chat_endpoint(request: ChatRequest):
#   db_conn = get_db_connection()
#   if not db_conn:
#     raise HTTPException(status_code=500, detail="Database connection failed")
      
#   try:
#     answer = get_agent_response(request.question)
    
#     cursor = db_conn.cursor()
#     query = "INSERT INTO chats (chat_user_id, question, answer) VALUES (%s, %s, %s)"
#     cursor.execute(query, (request.user_uuid, request.question, answer))
#     db_conn.commit()
#     cursor.close()
    
#     return {"answer": answer}
      
#   except Exception as e:
#     raise HTTPException(status_code=500, detail=str(e))
#   finally:
#     db_conn.close()

from fastapi import FastAPI

app = FastAPI(
    title="AI Agent PMB API"
)


@app.get("/")
def root():
    return {
        "message": "AI Agent PMB Backend Running"
    }