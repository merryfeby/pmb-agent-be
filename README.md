# Intelligent Agent PMB

Backend for a chatbot that answers admissions questions for ISTTS (Institut Sains dan Teknologi Terpadu Surabaya)

Prospective students ask the same things every admissions period: available programs, tuition, registration dates, required documents. This service answers those questions from the official admissions documents, remembers the conversation, and lets admins see how much the chatbot costs to run.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-pgvector-4169E1?logo=postgresql&logoColor=white)
![Cloud Run](https://img.shields.io/badge/Cloud_Run-4285F4?logo=googlecloud&logoColor=white)

## How it works

```mermaid
flowchart LR
    U[Student] --> W[Chat widget]
    W --> API[FastAPI]

    subgraph Backend
        API --> G[Guardrail agent]
        G -->|in scope| A[Admissions agent]
        A -->|search tool| R[(pgvector)]
        A <--> S[(Sessions)]
        A -.->|background write| T[(Token usage)]
    end

    A --> M[Gemini]
    ADM[Admin dashboard] --> API
```

1. The chat widget (a separate Next.js app, embedded as an iframe) sends the message to the FastAPI backend.
2. A guardrail agent checks that the message is about admissions. Off-topic or unsafe messages stop here.
3. The admissions agent (Google ADK) searches the pgvector knowledge base and answers from what it finds.
4. The session is saved to PostgreSQL, and token usage is logged in the background.

## Main parts

- **Admissions agent**: a Google ADK agent with a search tool over the knowledge base. A `before_tool_callback` limits the number of searches per question (`MAX_SEARCH_CALLS`). A callback is used because the model does not reliably follow a "search at most N times" instruction.
- **Guardrail agent**: runs before the main agent. It has no state, so it uses `InMemorySessionService`.
- **Session memory**: the main agent uses `DatabaseSessionService` (asyncpg, Supabase), so conversations survive restarts and work across multiple Cloud Run instances.
- **Token usage logging**: LLM and embedding calls, including ingestion, are recorded in the database. Monthly totals are exposed to the admin dashboard.
- **Reliability**: concurrency is limited with `asyncio.Semaphore`, failed calls are retried with exponential backoff, and connection pool and timeout settings are tuned.
- **Evaluation**: answer quality is scored with RAGAS.

## Tech stack

| Layer | Technology |
|---|---|
| API | FastAPI, Uvicorn |
| Agents | Google Agent Development Kit (ADK) |
| Models | Gemini (generation and embeddings) |
| Database | PostgreSQL with pgvector on Supabase, asyncpg |
| Evaluation | RAGAS |
| Deployment | Docker, Google Cloud Run |
| Frontend (separate repo) | Next.js widget and admin dashboard |

## Getting started

Requirements:

- Python 3.11 or newer
- A PostgreSQL database with the `pgvector` extension (Supabase works)
- A Google AI API key

Install:

```bash
git clone https://github.com/merryfeby/agentpmb-be.git
cd agentpmb-be

python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

Create a `.env` file:

```env
GOOGLE_API_KEY=your_gemini_api_key
DATABASE_URL=postgresql+asyncpg://user:password@host:5432/dbname
```

Run:

```bash
uvicorn main:app --reload --port 8000
```
