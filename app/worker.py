import os
from . import llm
from celery import Celery
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.types import Command
from . import store
from .graph import build

celery = Celery("agents", broker=os.getenv("REDIS_URL", "redis://redis:6379/0"))

@celery.task
def run(task_id, approved=None):
    row = store.sql("SELECT * FROM tasks WHERE id=%s", task_id)[0]
    llm.current_task.set(task_id)  # links model calls to this task
    # atomic claim: a duplicate delivery changes no row and stops here
    if not store.sql("UPDATE tasks SET status='running', pending=NULL WHERE id=%s AND status='queued'", task_id):
        return
    cfg = {"configurable": {"thread_id": task_id}, "recursion_limit": 50}
    try:
        with PostgresSaver.from_conn_string(store.DB) as saver:
            saver.setup()
            start = {"task_id": task_id, "session": row["session"], "request": row["request"]}
            out = build(saver).invoke(start if approved is None else Command(resume=approved), cfg)
        if "__interrupt__" in out:
            store.sql("UPDATE tasks SET status='waiting_approval', pending=%s WHERE id=%s AND status='running'",
                      out["__interrupt__"][0].value, task_id)
        else:
            store.sql("UPDATE tasks SET status='done', answer=%s WHERE id=%s AND status='running'", out["answer"], task_id)
    except Exception as e:
        store.log(task_id, "error", f"{type(e).__name__}: {e}")
        store.sql("UPDATE tasks SET status='failed' WHERE id=%s AND status='running'", task_id)