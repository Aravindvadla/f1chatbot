from fastapi import FastAPI
from pydantic import BaseModel
import os, re, requests
from datetime import datetime

# ---------------- FastAPI app ----------------
app = FastAPI(title="F1 Local Chatbot (Open APIs)")

@app.get("/")
def home():
    return {"message": "F1 Local Chatbot is running. Open /docs and use POST /ask."}

class Question(BaseModel):
    question: str

# ---------------- Lazy LLM loader ----------------
LLM = None
MODEL_PATH = r"C:\Users\aravi\f1chatbot\models\Phi-3-mini-4k-instruct-q4.gguf"

def get_llm():
    global LLM
    if LLM is None:
        from llama_cpp import Llama
        LLM = Llama(
            model_path=MODEL_PATH,
            n_ctx=2048,
            n_threads=os.cpu_count() or 8,
            verbose=False
        )
    return LLM

def ask_llm(system_prompt: str, user_prompt: str) -> str:
    # Use a plain instruction format (no special tags) to avoid echoed tokens
    llm = get_llm()
    prompt = (
        f"System: {system_prompt}\n"
        f"User: {user_prompt}\n"
        f"Assistant:"
    )
    out = llm(prompt, max_tokens=350, temperature=0.4, stop=["User:", "System:", "Assistant:"])
    return out["choices"][0]["text"].strip()

# ---------------- Free Open APIs ----------------
# Jolpica (Ergast-compatible mirror)
JOLPICA = "https://api.jolpi.ca/ergast"
# OpenF1 (free for historical/schedule; real-time requires paid tier)
OPENF1 = "https://api.openf1.org/v1"

def jolpica_get(path: str, params: dict | None = None) -> dict:
    url = f"{JOLPICA}{path}"
    r = requests.get(url, params=params or {}, timeout=30)
    r.raise_for_status()
    return r.json()

def openf1_get(path: str, params: dict | None = None) -> list:
    url = f"{OPENF1}{path}"
    r = requests.get(url, params=params or {}, timeout=15)
    r.raise_for_status()
    return r.json()

# ---------------- Jolpica helpers ----------------
def fetch_season_drivers(year: int) -> str:
    try:
        data = jolpica_get(f"/f1/{year}/drivers.json")
        dlist = data.get("MRData", {}).get("DriverTable", {}).get("Drivers", [])
        if not dlist:
            return f"(No driver data returned for {year}.)"
        lines = []
        for d in dlist:
            full = f"{d.get('givenName','')} {d.get('familyName','')}".strip()
            code = d.get("code") or ""
            num = d.get("permanentNumber") or ""
            tail = f" {code}" if code else ""
            tail += f" #{num}" if num else ""
            lines.append(f"- {full}{tail}")
        return f"Season {year} drivers (Jolpica):\n" + "\n".join(lines)
    except Exception as e:
        return f"(Could not fetch Jolpica drivers: {e})"

def fetch_driver_standings(year: int) -> str:
    try:
        data = jolpica_get(f"/f1/{year}/driverStandings.json")
        lists = data.get("MRData", {}).get("StandingsTable", {}).get("StandingsLists", [])
        if not lists:
            return f"(No driver standings for {year}.)"
        standings = lists[0].get("DriverStandings", [])
        if not standings:
            return f"(No driver standings for {year}.)"
        lines = []
        for row in standings:
            pos = row.get("position")
            pts = row.get("points")
            drv = row.get("Driver", {})
            full = f"{drv.get('givenName','')} {drv.get('familyName','')}".strip()
            lines.append(f"{pos}. {full} — {pts} pts")
        return f"Driver standings {year} (Jolpica):\n" + "\n".join(lines[:30])
    except Exception as e:
        return f"(Could not fetch Jolpica driver standings: {e})"

def fetch_constructor_standings(year: int) -> str:
    try:
        data = jolpica_get(f"/f1/{year}/constructorStandings.json")
        lists = data.get("MRData", {}).get("StandingsTable", {}).get("StandingsLists", [])
        if not lists:
            return f"(No constructor standings for {year}.)"
        standings = lists[0].get("ConstructorStandings", [])
        if not standings:
            return f"(No constructor standings for {year}.)"
        lines = []
        for row in standings:
            pos = row.get("position")
            pts = row.get("points")
            cons = row.get("Constructor", {})
            name = cons.get("name", "Constructor")
            lines.append(f"{pos}. {name} — {pts} pts")
        return f"Constructor standings {year} (Jolpica):\n" + "\n".join(lines[:20])
    except Exception as e:
        return f"(Could not fetch Jolpica constructor standings: {e})"

def fetch_champion(year: int, kind: str) -> str:
    """
    kind: 'driver' or 'constructor'
    Returns P1 from the corresponding standings.
    """
    if kind == "constructor":
        ctx = fetch_constructor_standings(year)
        header = f"Constructor standings {year} (Jolpica):"
    else:
        ctx = fetch_driver_standings(year)
        header = f"Driver standings {year} (Jolpica):"

    if ctx.startswith("("):  # error message
        return ctx
    # first line after header contains P1
    lines = ctx.splitlines()
    rows = [ln for ln in lines if ln and not ln.startswith(header)]
    if not rows:
        return f"(Could not determine {kind} champion for {year}.)"
    top = rows[0]
    label = "World Constructors' Champion" if kind == "constructor" else "World Drivers' Champion"
    return f"{label} {year}: {top}"

# ---------------- OpenF1 helper (schedule / next race) ----------------
def fetch_next_race_openf1() -> str:
    try:
        today = datetime.utcnow().date().isoformat()
        sessions = openf1_get("/sessions", {"date_start>=": today})
        future = sorted([s for s in sessions if s.get("date_start")], key=lambda s: s["date_start"])
        if not future:
            return "(No upcoming sessions found via OpenF1.)"
        race = next((s for s in future if (s.get("session_name") or "").lower() == "race"), future[0])
        when = race.get("date_start")
        name = race.get("meeting_name") or "Grand Prix"
        country = race.get("country_name") or ""
        return f"Next session via OpenF1:\n- {name} ({country}) — {when}\n- Session: {race.get('session_name')}"
    except Exception as e:
        return f"(Could not fetch OpenF1 schedule: {e})"

# ---------------- Main endpoint ----------------
@app.post("/ask")
def ask(q: Question):
    text = q.question.strip()
    q_lower = text.lower()
    m = re.search(r"\b(19|20)\d{2}\b", text)
    year = int(m.group(0)) if m else 2025

    # Keyword routing
    if "next race" in q_lower or "schedule" in q_lower:
        context = fetch_next_race_openf1()
    elif "constructor" in q_lower or ("team" in q_lower and "standing" in q_lower):
        context = fetch_constructor_standings(year)
    elif "standings" in q_lower:
        context = fetch_driver_standings(year)
    elif "champion" in q_lower or "title" in q_lower or "won the" in q_lower:
        kind = "constructor" if ("team" in q_lower or "constructor" in q_lower) else "driver"
        context = fetch_champion(year, kind)
    else:
        context = fetch_season_drivers(year)

    system = "You are an F1 assistant. Use the provided API context faithfully; if data is missing, say so."
    user = f"Question: {q.question}\n\nContext:\n{context}\n\nAnswer clearly:"
    answer = ask_llm(system, user)

    return {"answer": answer, "context_preview": context[:900]}
