# F1 Local Chatbot (FastAPI + local LLM)

A lightweight FastAPI service that answers Formula-1 questions by combining free public APIs (Jolpica/Ergast mirror + OpenF1) with a **local CPU LLM** via `llama-cpp-python`.  
No paid tokens required.

---

## 🚀 What it does
- Exposes a POST `/ask` endpoint that:
  1) Pulls live/context data from free F1 APIs  
  2) Routes by keyword (standings, champions, next race, drivers list, etc.)  
  3) Feeds that context + your question to a local LLM for a clean answer  
- Simple GET `/` health/home message

---

## 🗂 Project layout
## 🗂 Project layout
f1chatbot/
├─ app.py # FastAPI app (this file)
├─ requirements.txt # pinned deps (you generate with pip freeze)
├─ README.md
└─ .gitignore



---

## 🧰 Requirements
- Python 3.11+ recommended
- Windows (tested) / macOS / Linux
- Model file (GGUF) locally on disk (default path in code):



**Python deps (minimum):**
- `fastapi`
- `uvicorn`
- `requests`
- `pydantic`
- `llama-cpp-python`  *(CPU-only by default; uses all cores)*



Envs

.venv/
venv/

Python

pycache/
*.pyc
*.pyo
*.pyd
*.egg-info/

Models

models/.gguf
models/.bin

IDE/OS

.vscode/
.DS_Store



---

## 🔧 Setup

```bash
# In project root
python -m venv .venv
# Windows
.\.venv\Scripts\activate
# macOS/Linux
# source .venv/bin/activate

# Install deps
pip install fastapi uvicorn requests pydantic llama-cpp-python


If building llama-cpp-python fails on Windows:

Install “Desktop development with C++” via Visual Studio Build Tools, or

Try pip install --only-binary=:all: llama-cpp-python to use a prebuilt wheel.


▶️ Run
uvicorn app:app --reload --port 8000


Root: http://127.0.0.1:8000/

Swagger UI: http://127.0.0.1:8000/docs

To allow other devices on your LAN:

uvicorn app:app --reload --host 0.0.0.0 --port 8000



🧪 Try it
Health
curl http://127.0.0.1:8000/

Ask (examples)
# Who is the 2021 champion?
curl -X POST "http://127.0.0.1:8000/ask" ^
  -H "Content-Type: application/json" ^
  -d "{\"question\": \"Who won the 2021 title?\"}"

# Current driver standings (defaults to 2025 if no year in question)
curl -X POST "http://127.0.0.1:8000/ask" ^
  -H "Content-Type: application/json" ^
  -d "{\"question\": \"Show me the driver standings for 2024\"}"

# Constructor standings
curl -X POST "http://127.0.0.1:8000/ask" ^
  -H "Content-Type: application/json" ^
  -d "{\"question\": \"Which team is leading constructors 2023?\"}"

# Next race (OpenF1 schedule)
curl -X POST "http://127.0.0.1:8000/ask" ^
  -H "Content-Type: application/json" ^
  -d "{\"question\": \"When is the next race?\"}"


Keyword routing in /ask:

"next race" or "schedule" → OpenF1 upcoming session

"constructor" or "team" + "standing" → constructor standings

"standings" (no “constructor”) → driver standings

"champion" / "title" / "won the" → champions (driver or constructor)

otherwise → season driver list

A 4-digit year in the question (e.g., 2023) is auto-detected; otherwise default is 2025.

🌐 Free APIs used

Jolpica (Ergast-compatible)
https://api.jolpi.ca/ergast
Used for standings & season listings.

OpenF1
https://api.openf1.org/v1
Used for upcoming sessions / next race.

Both are unauthenticated for the endpoints this app uses. Real-time telemetry from OpenF1 may require a paid tier—this app uses public endpoints only.



Local LLM details

The app lazy-loads the model on first request:

from llama_cpp import Llama
LLM = Llama(
    model_path=MODEL_PATH,
    n_ctx=2048,
    n_threads=os.cpu_count() or 8,
    verbose=False
)


Prompts use a simple System/User/Assistant style with stop tokens to reduce echoes.

Adjust n_threads, n_ctx, max_tokens, or temperature in app.py to tune speed/quality.

If you change the model file name/location, update MODEL_PATH.

Troubleshooting

OSError: GGUF not found or file path errors
Check MODEL_PATH exists and is correct (Windows backslashes okay, raw string used).

llama-cpp build errors on Windows
Install VS Build Tools (with C++), then reinstall:
pip install --force-reinstall --no-cache-dir llama-cpp-python
Or try prebuilt wheel:
pip install --only-binary=:all: llama-cpp-python

Server runs but answers are empty/odd
Model may be too small or stop tokens too aggressive. Try increasing max_tokens or removing stop for debugging.

Port already in use
uvicorn app:app --reload --port 8010