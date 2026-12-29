import os, secrets, uuid
import httpx
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from . import agents, metrics, store
from .worker import run

def auth(x_api_key: str = Header("")):
    expected = os.getenv("APP_API_KEY", "")
    if not expected or not secrets.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(401, "Invalid API key")

@asynccontextmanager
async def lifespan(_):
    store.init()
    metrics.init()
    yield

app = FastAPI(title="Agent Team", lifespan=lifespan, dependencies=[Depends(auth)])

class NewTask(BaseModel):
    request: str = Field(min_length=1, max_length=4000)
    session: str = Field("default", max_length=64)

class Decision(BaseModel):
    approved: bool

@app.post("/tasks")
def create(body: NewTask):
    task_id = str(uuid.uuid4())
    store.sql("INSERT INTO tasks(id,session,request,status) VALUES(%s,%s,%s,'queued')",
              task_id, body.session, body.request)
    run.apply_async((task_id,), task_id=task_id)  # known id, so it can be stopped
    return {"id": task_id}

@app.post("/tasks/{task_id}/cancel")
def cancel(task_id: str):
    changed = store.sql("""UPDATE tasks SET status='cancelled', pending=NULL
        WHERE id=%s AND status IN ('queued','running','waiting_approval')""", task_id)
    if not changed:
        raise HTTPException(409, "Task has already finished")
    store.log(task_id, "human", "Stopped by user")
    run.app.control.revoke(task_id, terminate=True)  # also aborts a model call in progress
    return {"ok": True}

@app.get("/agents")
def list_agents(session: str = "default"):
    return agents.listing(session)

@app.get("/tasks")
def list_tasks(session: str = "default"):
    return store.sql("SELECT * FROM tasks WHERE session=%s ORDER BY created", session)

@app.get("/tasks/{task_id}/events")
def events(task_id: str):
    return store.sql("SELECT agent,message,created FROM events WHERE task_id=%s ORDER BY id", task_id)

@app.post("/tasks/{task_id}/approval")
def approve(task_id: str, body: Decision):
    changed = store.sql("UPDATE tasks SET status='queued' WHERE id=%s AND status='waiting_approval'", task_id)
    if not changed:
        raise HTTPException(409, "Task is not waiting for approval")
    store.log(task_id, "human", f"approved={body.approved}")
    run.apply_async((task_id, body.approved), task_id=task_id)
    return {"ok": True}

def loaded_models():
    try:
        url = os.getenv("OLLAMA_URL", "http://localhost:11434")
        found = httpx.get(f"{url}/api/ps", timeout=3).raise_for_status().json()["models"]
        return [{"model": m["name"], "memory_GB": round(m["size"] / 1e9, 1)} for m in found]
    except (httpx.HTTPError, KeyError, ValueError):
        return None

@app.get("/overview")
def overview(session: str = "default"):
    tasks = store.sql("SELECT * FROM tasks WHERE session=%s ORDER BY created DESC LIMIT 20", session)
    for t in tasks:
        t["events"] = events(t["id"])
    return {"tasks": tasks, "agents": agents.listing(session),
            "models": metrics.summary(session), "loaded": loaded_models()}