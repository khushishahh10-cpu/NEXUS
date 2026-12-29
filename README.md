# NEXUS

A local multi-agent workflow system. Agents plan a request, carry out the tasks,
check the results and pause for human approval before sending anything.
The language model (Qwen) runs locally through Ollama.

## Features
- Task planning with dependency checks and parallel branches
- Specialist agents created on demand
- Memory for conversations and facts
- Human approval for outgoing webhook messages
- Retries for failed tasks
- Live dashboard with workflow graph, logs, model usage and themes

## Tech stack
Python, LangGraph, Ollama, FastAPI, Celery, Redis, PostgreSQL, ChromaDB,
Streamlit, Docker Compose

## Run it locally
1. Install Docker and Ollama.
2. `ollama pull qwen3.5:4b` and `ollama pull nomic-embed-text`
3. `cp .env.example .env`, then set `APP_API_KEY` and `OLLAMA_MODEL=qwen3.5:4b`
4. `docker compose up --build -d`
5. Open http://localhost:8501

## Tests
`docker compose run --rm api python -m pytest`

## Limitations
- Slow on low-memory machines
- Research uses Wikipedia only
- The verifier uses the same model as the other agents
- Single API key and no dashboard login, so not ready for public hosting
