import html, os
from datetime import datetime
from zoneinfo import ZoneInfo
import httpx
import streamlit as st
from app.dashboard import AGENTS, active, analyse, colored

api = httpx.Client(base_url=os.getenv("API_URL", "http://api:8000"),
                   headers={"X-API-Key": os.getenv("APP_API_KEY", "")}, timeout=20)
st.set_page_config(page_title="Nexus", layout="wide")
st.markdown("""<style>
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:8px 0 16px}
.card{border:1px solid #80808066;border-radius:14px;padding:14px;background:#80808014;color:inherit;min-height:118px}
.card small{opacity:.7;display:block;margin-top:6px;overflow-wrap:anywhere}
.working{border-color:#a78bfa;animation:pulse 1.2s infinite}.done{border-color:#22c55e}
@keyframes pulse{0%{box-shadow:0 0 0 0 #a78bfacc}100%{box-shadow:0 0 0 14px #a78bfa00}}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;background:#22c55e;animation:pulse 1.2s infinite}
</style>""", unsafe_allow_html=True)
st.markdown("""<style>
[data-testid="stHeaderActionElements"]{display:none}
.phantom{font-size:clamp(2rem,6vw,3.6rem);font-weight:900;letter-spacing:.12em;animation:float 5s ease-in-out infinite}
.phantom span{background:linear-gradient(90deg,#8b5cf6,#ec4899,#06b6d4,#8b5cf6);background-size:300% 100%;
 -webkit-background-clip:text;background-clip:text;color:transparent!important;animation:flow 8s linear infinite}
.tag{opacity:.75;letter-spacing:.2em;margin-bottom:12px}
@keyframes flow{to{background-position:-300% 0}}
@keyframes float{50%{transform:translateY(-6px)}}
@media (prefers-reduced-motion:reduce){.phantom,.phantom span{animation:none}}
</style>
<div class="phantom"><span>NEXUS</span></div>
""", unsafe_allow_html=True)
session = st.sidebar.text_input("Conversation ID", "default")
THEMES = {"App setting": None, "Midnight": ("#0b1020", "#141b34", "#a78bfa"),
          "Ocean": ("#04202c", "#0a3344", "#22d3ee"), "Forest": ("#0c1a12", "#15291d", "#4ade80"),
          "Disco": ("#1a0b2e", "#2d1150", "#ff4fd8")}
choice = st.sidebar.selectbox("Theme", list(THEMES))
DISCO = """<style>
@property --a{syntax:"<angle>";inherits:true;initial-value:0deg}
@keyframes spin{to{--a:360deg}}
@keyframes turn{to{transform:rotate(360deg)}}
@keyframes drift{to{background-position:240px 0,0 0}}
@keyframes breathe{50%{box-shadow:0 0 26px #22d3eeaa}}
[data-testid="stApp"]{animation:spin 30s linear infinite;color:#f5f3ff!important;
 background:radial-gradient(ellipse at 20% 0%,#3b0a63 0,#12062b 45%,#050316 100%)!important}
[data-testid="stHeader"],[data-testid="stBottom"]>div{background:transparent!important}
[data-testid="stSidebar"]{background:#10072aee!important;border-right:1px solid #c026d366}
/* light beams: only transform is animated */
[data-testid="stApp"]::before{content:"";position:fixed;inset:-60%;pointer-events:none;z-index:999;
 mix-blend-mode:screen;opacity:.09;animation:turn 60s linear infinite;
 background:conic-gradient(#0000 0 30deg,#ff2bd6 45deg,#0000 60deg 130deg,#22d3ee 145deg,#0000 160deg 250deg,#8b5cf6 265deg,#0000 280deg)}
/* disco ball */
[data-testid="stApp"]::after{content:"";position:fixed;top:64px;right:28px;width:120px;height:120px;border-radius:50%;
 pointer-events:none;z-index:999;mix-blend-mode:screen;opacity:.35;animation:drift 24s linear infinite;
 background:repeating-linear-gradient(90deg,#0000 0 10px,#050316 10px 12px),
 repeating-linear-gradient(0deg,#22d3ee 0 10px,#050316 10px 12px);
 box-shadow:inset -22px -18px 34px #050316,0 0 40px #c026d3}
h1{text-shadow:0 0 14px #ff2bd6,0 0 30px #22d3ee}
.card,[data-testid="stMetric"],[data-testid="stExpander"] details,[data-testid="stApp"] button{
 background:linear-gradient(145deg,#ffffff1f,#ffffff08 40%,#0a0420cc)!important;backdrop-filter:blur(6px);
 border:1px solid hsl(calc(var(--a) + 290deg) 90% 65%)!important;
 box-shadow:0 0 16px hsl(calc(var(--a) + 290deg) 90% 60% / .45),inset 0 1px 0 #ffffff40!important}
.card.working{animation:breathe 4s ease-in-out infinite;border-width:2px!important}
[data-testid="stGraphVizChart"]{background:#0a0420cc;border-radius:16px;padding:8px}
[data-testid="stGraphVizChart"] g.node{filter:drop-shadow(0 0 7px hsl(calc(var(--a) + 190deg) 95% 65%))}
@media (max-width:700px){[data-testid="stApp"]::after{display:none}}
@media (prefers-reduced-motion:reduce){[data-testid="stApp"],[data-testid="stApp"]::before,[data-testid="stApp"]::after,.card.working{animation:none!important}}
</style>"""
if THEMES[choice]:
    bg, panel, accent = THEMES[choice]
    st.markdown(f"""<style>
[data-testid="stApp"],[data-testid="stHeader"],[data-testid="stBottom"]>div{{background:{bg};color:#e5e7eb}}
[data-testid="stSidebar"],[data-testid="stChatInput"]>div{{background:{panel}}}
[data-testid="stApp"] :is(h1,h2,h3,p,label,span,[data-testid="stMetricValue"],[data-testid="stText"]){{color:#e5e7eb}}
[data-testid="stChatInput"] textarea{{color:#e5e7eb}}
[data-testid="stApp"] button{{background:{panel};border-color:{accent}}}
.card.working{{border-color:{accent}}}
</style>""", unsafe_allow_html=True)
if choice == "Disco":
    st.markdown(DISCO, unsafe_allow_html=True)

if prompt := st.chat_input("Give your agents a mission"):
    try:
        api.post("/tasks", json={"request": prompt, "session": session}).raise_for_status()
        st.session_state.pop("task", None)  # jump to the new task
    except httpx.HTTPError as e:
        st.error(f"Could not send: {e}")

ZONE = ZoneInfo(os.getenv("TIMEZONE", "America/New_York"))

def us_time(stamp=None):
    moment = datetime.fromisoformat(stamp) if stamp else datetime.now(ZONE)
    return moment.astimezone(ZONE).strftime("%I:%M:%S %p %Z")

def cards(t, info):
    working = active(t["events"], t["status"], info["states"])
    last = {e["agent"]: e["message"] for e in t["events"] if e["agent"] in AGENTS}
    out = ""
    for key, title in AGENTS.items():
        kind, label = (("working", "● working") if key in working else
                       ("done", "✔ reported") if key in last else ("", "○ idle"))
        out += (f'<div class="card {kind}"><b>{title}</b><br>{label}'
                f'<small>{html.escape(last.get(key, "")[:80])}</small></div>')
    st.markdown(f'<div class="grid">{out}</div>', unsafe_allow_html=True)

@st.fragment(run_every=2)
def board():
    try:
        data = api.get("/overview", params={"session": session}).raise_for_status().json()
    except httpx.HTTPError as e:
        st.error(f"Backend unavailable: {e}")
        return
    st.markdown(f'<span class="dot"></span>&nbsp; Live · updated {us_time()}',
                unsafe_allow_html=True)
    tasks = {t["id"]: t for t in data["tasks"]}
    if not tasks:
        st.info("No missions yet. Type one below.")
        return
    calls = sum(m["calls"] for m in data["models"])
    tokens = sum((m["input_tokens"] or 0) + (m["output_tokens"] or 0) for m in data["models"])
    loaded = ", ".join(m["model"] for m in data["loaded"] or []) or "none loaded"
    for col, (label, value) in zip(st.columns(4), [
            ("Missions (last 20)", len(tasks)), ("Model calls", calls), ("Tokens", f"{tokens:,}"), ("In memory", loaded)]):
        col.metric(label, value, border=True)
    # show the mission being worked on; if none is running, the newest one
    chosen = next((i for i, x in tasks.items() if x["status"] == "running"), next(iter(tasks)))
    if st.toggle("View older missions", key="history"):
        chosen = st.selectbox("Mission", list(tasks), key="task",
                              format_func=lambda i: tasks[i]["request"][:70] if i in tasks else i)
    t = tasks[chosen]
    st.markdown("**Mission**")
    st.text(t["request"])
    info = analyse(t["events"], t["status"])
    st.subheader(t["status"].replace("_", " ").title())
    if t["status"] in ("queued", "running", "waiting_approval"):
        if st.button("⏹ Stop task", key="stop" + t["id"], type="primary"):
            r = api.post(f"/tasks/{t['id']}/cancel")
            if r.is_error:
                st.error(r.text)
            else:
                st.rerun(scope="fragment")
    cards(t, info)
    for w in (x for x in tasks.values() if x["status"] == "waiting_approval"):
        st.warning("Approval needed")
        st.text(w["pending"])
        for col, label, ok in zip(st.columns(2), ("Approve", "Reject"), (True, False)):
            if col.button(label, key=label + w["id"], use_container_width=True):
                r = api.post(f"/tasks/{w['id']}/approval", json={"approved": ok})
                if r.is_error:
                    st.error(r.text)
    left, right = st.columns([3, 2])
    with left:
        st.markdown("**Workflow**")
        if info["states"]:
            st.graphviz_chart(colored(info["graph"], info["states"]), use_container_width=True)
        else:
            st.caption("No task graph for this mission yet.")
        if t["answer"]:
            st.success("Final result")
            st.write(t["answer"])
    with right:
        st.markdown(f"**Live feed** · retries: {info['retries']}")
        with st.container(height=380):
            for e in reversed(t["events"]):
                if e["agent"] != "graph":
                    st.text(f"{us_time(e['created'])}  {e['agent']}\n{e['message'][:200]}")
        for err in info["errors"]:
            st.error(err)
    with st.expander("Model performance and created agents"):
        st.dataframe(data["models"], use_container_width=True)
        for a in data["agents"]:
            st.text(f"{a['name']}: {a['role']}")
board()