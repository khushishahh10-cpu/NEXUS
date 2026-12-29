"""PostgreSQL: tasks, history, agent log. ChromaDB: long-term facts."""
import os, uuid
import psycopg
from psycopg.rows import dict_row

DB = os.getenv("DATABASE_URL", "postgresql://app:app@postgres:5432/app")

def sql(query, *args):
    with psycopg.connect(DB, row_factory=dict_row) as con:
        cur = con.execute(query, args)
        return cur.fetchall() if cur.description else cur.rowcount

def init():
    sql("""CREATE TABLE IF NOT EXISTS tasks(id text PRIMARY KEY, session text, request text,
           status text, answer text, pending text, created timestamptz DEFAULT now())""")
    sql("""CREATE TABLE IF NOT EXISTS events(id serial PRIMARY KEY, task_id text,
           agent text, message text, created timestamptz DEFAULT now())""")

def log(task_id, agent, message):
    sql("INSERT INTO events(task_id,agent,message) VALUES(%s,%s,%s)", task_id, agent, str(message)[:2000])

def history(session):
    rows = sql("""SELECT request, answer FROM tasks WHERE session=%s AND status='done'
                  ORDER BY created DESC LIMIT 5""", session)
    return "\n".join(f"User: {r['request']}\nAssistant: {r['answer']}" for r in reversed(rows))

def _facts():
    import chromadb
    client = chromadb.HttpClient(host=os.getenv("CHROMA_HOST", "chroma"), port=8000)
    return client.get_or_create_collection("facts_ollama", embedding_function=None)

def _embed(text):
    from langchain_ollama import OllamaEmbeddings
    model = OllamaEmbeddings(model="nomic-embed-text",
                             base_url=os.getenv("OLLAMA_URL", "http://localhost:11434"))
    return model.embed_query(text)

def recall(query):
    docs = _facts().query(query_embeddings=[_embed(query)], n_results=5)["documents"]
    return "\n".join(docs[0]) if docs else ""

def remember(fact):
    _facts().add(ids=[str(uuid.uuid4())], embeddings=[_embed(fact)], documents=[fact])