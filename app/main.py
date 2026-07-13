from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import auth_router, dashboard_router, document_router, chat_router, logs_router, user_router, adminchat_router, costreport_router

app = FastAPI(title="Agent PMB ISTTS API")

app.add_middleware(
	CORSMiddleware,
	allow_origins=["http://localhost:3001", "http://localhost:3002", "https://knowledgebasepmb-app.vercel.app", "https://agentpmb-app.vercel.app"], 
	allow_credentials=True,
	allow_methods=["*"], 
	allow_headers=["*"], 
)

app.include_router(auth_router.router)
app.include_router(document_router.router)
app.include_router(dashboard_router.router)
app.include_router(chat_router.router)
app.include_router(adminchat_router.router)
app.include_router(logs_router.router)
app.include_router(user_router.router)
app.include_router(costreport_router.router)

@app.get("/")
def read_root():
	return {"message": "Agent PMB ISTTS API"}

