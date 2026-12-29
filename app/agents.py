"""Agent Factory: design, validate, store and reuse specialist agents per conversation."""
import json, os, re
from pydantic import BaseModel, Field, field_validator
from . import store

TOOLS = {"calculate": "arithmetic with + - * /", "wikipedia": "encyclopedia lookup"}
MAX_PER_TASK = int(os.getenv("MAX_AGENTS_PER_TASK", "2"))
MAX_STORED = int(os.getenv("MAX_AGENTS_PER_SESSION", "10"))

class AgentSpec(BaseModel):
    name: str = Field(description="short snake_case name")
    role: str = Field(min_length=3, max_length=200)
    responsibilities: list[str] = Field(default_factory=list, max_length=4)
    instructions: str = Field(min_length=10, max_length=1000)
    tools: list[str] = Field(default_factory=list, max_length=2)

    @field_validator("name")
    @classmethod
    def valid_name(cls, v):
        v = re.sub(r"[ -]+", "_", v.strip().lower())
        if not re.fullmatch(r"[a-z][a-z0-9_]{2,39}", v):
            raise ValueError("name must be snake_case, 3-40 characters")
        return v

    @field_validator("tools")
    @classmethod
    def allowed_tools(cls, v):
        if set(v) - set(TOOLS):
            raise ValueError(f"unknown tools: {set(v) - set(TOOLS)}")
        return v

def enabled():
    return os.getenv("DYNAMIC_AGENTS", "true").lower() == "true"

def listing(session):
    store.sql("""CREATE TABLE IF NOT EXISTS agents(session text, name text, spec text,
                 created timestamptz DEFAULT now(), PRIMARY KEY(session, name))""")
    rows = store.sql("SELECT spec FROM agents WHERE session=%s ORDER BY created", session)
    return [json.loads(r["spec"]) for r in rows]

def get_or_create(session, need, ask):
    """Returns (spec, reused). Raises if the design is invalid or the limit is reached."""
    existing = {a["name"]: a for a in listing(session)}
    known = "\n".join(f"- {n}: {a['role']}" for n, a in existing.items()) or "none"
    spec = ask(f"""Provide a specialist agent for this need: {need}
If an existing agent fits, return its exact name. Otherwise design a new one with a role,
up to 4 responsibilities and specific instructions.
Allowed tools: {TOOLS}. Give only the tools the need requires, or none.
Existing agents:\n{known}""", AgentSpec)
    if spec.name in existing:
        return AgentSpec(**existing[spec.name]), True  # the stored definition wins
    if len(existing) >= MAX_STORED:
        raise RuntimeError("agent limit reached")
    store.sql("INSERT INTO agents(session,name,spec) VALUES(%s,%s,%s) ON CONFLICT DO NOTHING",
              session, spec.name, spec.model_dump_json())
    return spec, False