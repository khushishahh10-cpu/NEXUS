"""Real model-call measurements. Recording must never break a task."""
import logging
from . import store

def init():
    store.sql("""CREATE TABLE IF NOT EXISTS llm_calls(task_id text, model text, purpose text,
        seconds real, input_tokens int, output_tokens int, ok boolean, created timestamptz DEFAULT now())""")

def record(*row):
    try:
        store.sql("""INSERT INTO llm_calls(task_id,model,purpose,seconds,input_tokens,output_tokens,ok)
                     VALUES(%s,%s,%s,%s,%s,%s,%s)""", *row)
    except Exception:
        logging.exception("could not record model call")

def summary(session):
    return store.sql("""SELECT model, purpose, count(*) AS calls, round(avg(seconds)::numeric,1)::float AS avg_seconds,
        sum(input_tokens) AS input_tokens, sum(output_tokens) AS output_tokens,
        count(*) FILTER (WHERE NOT ok) AS errors
        FROM llm_calls JOIN tasks ON tasks.id=llm_calls.task_id WHERE session=%s
        GROUP BY model, purpose ORDER BY model, purpose""", session)