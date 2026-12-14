# Daily Brew Support Suite

A 100% free-stack AI customer support and order-operations suite for **Daily Brew** coffee, built with **FastAPI + SQLite + BM25** on the backend and **React + Vite + plain CSS** on the frontend.

---

## Key Features

### 1. Brew Buddy AI Chat (`/chat`)
Compares a naive **Baseline** (full knowledge base + large model) against an **Optimized** pipeline:
- **SQLite Answer Cache:** Normalizes questions by country (`IN` / `AE`) for instant `< 20ms` repeat responses (`0` tokens).
- **Zero-Token Order Lookup:** Detects Order IDs (`DB...`), 10-digit phone numbers, or AWBs (`DL...`/`BD...`/`DT...`/`EE...`) directly in chat messages and replies from SQLite (`0` LLM tokens).
- **Skip-LLM Intent Gate:** Handles routine order-status/tracking questions without calling the LLM.
- **BM25 Retrieval + Hinglish Expansion:** Retrieves top-3 KB snippets with zero-cost Hinglish-to-English query expansion (`kitne din`, `chalega`, `kitna`, `kaise`, `chhoot`) and low-confidence detection (e.g., `decaf`).
- **Smart Model Routing:** Routes medical, angry, and low-confidence queries to `BIG_MODEL`, and standard queries to `SMALL_MODEL`.
- **Medical Safety Guardrail:** Enforces `"consult your doctor"` on health, pregnancy, heart, and medication questions.
- **Multi-Country Overlay:** Supports India (`IN`) and Dubai/UAE (`AE`) overlays without duplicating base KB files.

### 2. 15-Question Evaluation Dashboard (`/eval`)
- Runs **Baseline** vs **Optimized** across 15 curated questions (English, Hinglish, medical, off-topic, angry customer, order status, and unanswerable).
- Tracks **real provider token counts** (`usage` / `usageMetadata`), latency, route distribution, and estimated production cost per 1,000 questions in ₹ (`INR`) using published rates in `backend/config/pricing.json`.
- Supports manual **Good / Bad** scoring per question (`PATCH /api/eval/score`) and optional LLM-as-judge (`backend/eval/judge.py`).

### 3. Order Lookup & Delayed Shipments (`/orders`)
- Unified search box that auto-detects **Order ID**, **10-digit phone**, or **AWB** and returns **all orders** for that customer sorted newest-first.
- Automatically flags **Delayed Shipments** (`status == "shipped"` and `> 7 days` old relative to `TODAY_OVERRIDE`).

### 4. Support Ticket Queue (`/tickets`)
- Lists open support tickets enriched with each customer's **latest order**, **delayed** badge, and **Multi-Ticket** badge (`> 1` open ticket).
- Generates status-aware suggested replies (`packed`, `shipped`, `delivered`, `returned`) with editable drafts saved to SQLite and one-click clipboard copy.

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Backend** | Python 3.11+, FastAPI, Uvicorn, Pydantic v2, `httpx`, `rank-bm25`, `pytest` |
| **Database** | Local SQLite (`sqlite3`, B-Tree indexed, no ORM) |
| **Frontend** | React 18, React Router v6, Vite 5, plain CSS (mobile-friendly at `375px`) |
| **LLM Providers** | Provider-agnostic `httpx` wrapper: Google Gemini (free tier), Groq (free tier), OpenAI, Anthropic Claude |

---

## Project Structure

```text
daily_brew/
├── backend/
│   ├── app/
│   │   ├── main.py             # FastAPI app, CORS, lifespan DB init
│   │   ├── config.py           # Environment config (.env loader)
│   │   ├── db.py               # SQLite schema & B-Tree indexes
│   │   ├── schemas.py          # Pydantic v2 models
│   │   ├── routers/            # chat.py, eval.py, orders.py, tickets.py
│   │   ├── brewbuddy/          # llm.py, kb_loader.py, retriever.py, router.py, safety.py, cache.py, cost.py, baseline.py, optimized.py
│   │   └── support/            # search.py, flags.py, replies.py
│   ├── config/                 # countries.json, pricing.json
│   ├── kb/                     # Base knowledge base (kb-001.json ... kb-017.json)
│   ├── kb_ae/                  # Dubai/UAE overlay entries
│   ├── data/                   # orders.csv (1,000), tickets.csv (60), dailybrew.db
│   ├── eval/                   # questions.txt, expected.md, run_eval.py, judge.py
│   ├── scripts/                # generate_data.py, seed_db.py, benchmark_search.py
│   ├── tests/                  # 17 unit tests (0 real LLM API calls)
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── pages/              # Chat.jsx, Eval.jsx, Orders.jsx, Tickets.jsx
│   │   ├── components/         # NavBar, ChatBubble, StatBadge, OrderTable, TicketCard, ResultsTable
│   │   ├── api.js
│   │   └── styles.css
│   ├── index.html
│   ├── package.json
│   └── .env.example
└── docs/
    ├── SCALING.md              # 100,000-row SQLite B-Tree benchmark & query plans
    └── SYSTEM_BLUEPRINT.md     # Full architecture & replication guide
```

---

## Quick Start

### 1. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
copy .env.example .env
```
Edit `backend/.env` and add your free-tier **Gemini** or **Groq** API key:
```env
LLM_PROVIDER=gemini
LLM_API_KEY=your_free_api_key_here
SMALL_MODEL=gemini-3.5-flash-lite
BIG_MODEL=gemini-3.1-flash-lite
```

### 2. Generate Data & Seed SQLite
```powershell
.\.venv\Scripts\python.exe scripts/generate_data.py
.\.venv\Scripts\python.exe scripts/seed_db.py
```
This creates **1,000 orders** and **60 tickets** in `backend/data/dailybrew.db`.

### 3. Run Unit Tests
```powershell
.\.venv\Scripts\pytest.exe tests/ -v
```

### 4. Start the Backend API
```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --port 8000
```

### 5. Start the Frontend (New Terminal)
```powershell
cd frontend
copy .env.example .env
npm install
npm run dev
```
Open **http://localhost:5173** in your browser.

---

## Scaling & Documentation
- **1 Lakh (100,000) Row Scaling:** Indexed lookups (`customer_phone`, `order_id`, `awb`) drop from ~26–32 ms to **< 1 ms** using SQLite B-Tree indexes. See [docs/SCALING.md](docs/SCALING.md) and run:
  ```powershell
  .\backend\.venv\Scripts\python.exe backend/scripts/benchmark_search.py
  ```
- **Full System Blueprint:** See [docs/SYSTEM_BLUEPRINT.md](docs/SYSTEM_BLUEPRINT.md) for the complete architecture, API reference, and team onboarding guide.
