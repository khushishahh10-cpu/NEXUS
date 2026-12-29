# Multi-Agent Workflow System

```mermaid
flowchart LR
  U[User] --> UI[Streamlit] --> API[FastAPI] --> Q[Redis/Celery] --> M[Memory] --> P[Planning] --> S[Supervisor]
  S --> R[Research] --> S
  S --> E[Execution] --> S
  S --> H[Human approval] --> S
  S --> V[Verification] --> A[Supervisor's final answer]
  V -->|retry| P
  V -->|uncertain| H
```

## Run
1. Install Ollama, run `ollama pull qwen3:8b`, then `cp .env.example .env` and set `APP_API_KEY`.
   On Linux, start Ollama with `OLLAMA_HOST=0.0.0.0` so Docker can reach it (keep port 11434 firewalled).
2. `docker compose up --build`
3. Open http://localhost:8501 (API docs: http://localhost:8000/docs; send the X-API-Key header).

Tests: `docker compose run --rm api python -m pytest`

## Design choices and limits
- Streamlit instead of React; one shared API key (single user).
- Research uses Wikipedia only. LLM calls run inside Celery workers.
- Database password is for local use only.
