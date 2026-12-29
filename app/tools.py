import ast, operator, os
import httpx

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}

def calculate(expression):
    def ev(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in OPS:
            return OPS[type(n.op)](ev(n.left), ev(n.right))
        raise ValueError("only + - * / on numbers")
    return ev(ast.parse(expression, mode="eval").body)

def wikipedia(query):
    r = httpx.get("https://en.wikipedia.org/w/api.php", timeout=20,
                  headers={"User-Agent": "agent-team-demo/1.0"},
                  params={"action": "query", "format": "json", "generator": "search",
                          "gsrsearch": query, "gsrlimit": 3, "prop": "extracts",
                          "exintro": 1, "explaintext": 1})
    r.raise_for_status()
    pages = r.json().get("query", {}).get("pages", {}).values()
    return "\n\n".join(f"{p['title']}: {p.get('extract', '')[:1200]}" for p in pages) or "No results."

def send_webhook(text):
    url = os.getenv("WEBHOOK_URL")
    if not url:
        return "NOT SENT: WEBHOOK_URL is not configured."
    httpx.post(url, json={"text": text}, timeout=20).raise_for_status()
    return f"Sent: {text}"
