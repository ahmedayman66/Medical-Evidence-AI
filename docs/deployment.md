# Medical Evidence RAG — Deployment & Operations Guide

This guide details containerization, local execution, and production deployment for the **Medical Evidence RAG** system.

---

## 1. Deployment Architecture

```mermaid
graph TD
    Client["Clinical Web Browser"] -->|Port 3000| Frontend["Next.js Container<br/>(Standalone Node.js Runtime)"]
    Frontend -->|Port 8000 REST| Backend["FastAPI Backend Container<br/>(Python 3.11-slim + Uvicorn)"]
    Backend --> Data["Official Artifacts Volume<br/>(chunks.jsonl, final_embeddings.npz)"]
    Backend --> OpenRouter["OpenRouter / LLM Provider<br/>(HTTPS API)"]
```

---

## 2. Environment Variables Reference

Create a `.env` file in the project root based on `.env.example`:

```bash
# Core API Keys
OPENAI_API_KEY=sk-or-v1-your-api-key-here
OPENAI_BASE_URL=https://openrouter.ai/api/v1
GENERATION_MODEL=gpt-5.6-luna

# FastAPI Backend Settings
API_HOST=0.0.0.0
API_PORT=8000
FRONTEND_ORIGIN=http://localhost:3000
REQUEST_TIMEOUT=30.0
MAX_QUERY_LENGTH=1000
LOG_LEVEL=INFO

# Frontend Settings
NEXT_PUBLIC_API_URL=http://localhost:8000
```

---

## 3. Docker Compose Deployment (Recommended)

### Starting the Stack
```bash
docker compose up --build -d
```

### Checking Service Logs
```bash
# Backend logs
docker compose logs -f backend

# Frontend logs
docker compose logs -f frontend
```

### Stopping the Stack
```bash
docker compose down
```

---

## 4. Local Native Execution (Without Docker)

### Step 1: Initialize Virtual Environment & Install Dependencies
```bash
# In project root
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install fastapi uvicorn httpx
```

### Step 2: Start FastAPI Backend
```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000
```
Backend will be available at `http://localhost:8000`. Swagger API documentation is available at `http://localhost:8000/docs`.

### Step 3: Start Next.js Frontend
```bash
cd frontend
npm install
npm run dev
```
Frontend will be available at `http://localhost:3000`.

---

## 5. Verification & Smoke Testing

Run the automated end-to-end smoke test to verify all endpoints and the live pipeline:

```bash
python -m scripts.pipeline api-smoke
```
Results are saved to `data/processed/day5_smoke_test.json`.
