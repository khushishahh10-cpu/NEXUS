import os, time
from contextvars import ContextVar
from langchain_ollama import ChatOllama
from . import metrics

current_task = ContextVar("current_task", default="")

def ask(prompt, schema=None):
    name = os.getenv("OLLAMA_MODEL", "qwen3.5:4b")
    model = ChatOllama(model=name, base_url=os.getenv("OLLAMA_URL", "http://localhost:11434"),
                       temperature=0, keep_alive="30m", reasoning=False,
                       num_ctx=int(os.getenv("OLLAMA_NUM_CTX", "4096")), client_kwargs={"timeout": 300})
    purpose = schema.__name__ if schema else "text"
    start, raw, ok = time.perf_counter(), None, False
    try:
        if schema:
            out = model.with_structured_output(schema, method="json_schema", include_raw=True).invoke(prompt)
            raw = out["raw"]
            if out["parsed"] is None:
                raise out["parsing_error"] or ValueError("model returned no structured output")
            result = out["parsed"]
        else:
            raw = model.invoke(prompt)
            result = raw.content
        ok = True
        return result
    finally:
        used = getattr(raw, "usage_metadata", None) or {}
        metrics.record(current_task.get(), name, purpose, time.perf_counter() - start,
                       used.get("input_tokens", 0), used.get("output_tokens", 0), ok)