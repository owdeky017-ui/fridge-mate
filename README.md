# FridgeMate

A full-stack shelf-life tracker, cooking history log, grocery planner, and receipt/price book built for everyday shopping in Ireland (Aldi, Lidl, Tesco, Dunnes) and home-cooked leftovers.

## Features

- **Three Storage Zones & Three Separated Sections**: Track items across **Fridge**, **Freezer**, and **Pantry**, cleanly separated into **01 Opened & Half-Used**, **02 Cooked Dishes**, and **03 Sealed Retail Packs**.
- **Irish Retail Sealed vs. Opened Presets**: Separate shelf-life defaults for unopened supermarket packaging and stricter post-opening fridge days.
- **Smart State Transitions**:
  - One-click **Open / Half** automatically tightens the expiry date to the shorter post-opening shelf life (never exceeding the original Use-By date).
  - One-click **Move to Freezer** shifts the item to the freezer and extends its shelf life.
- **One-Stop Cooked Dish & History Logging**: Log a cooked dish (with or without leftovers), automatically save it to **Cooking History**, and update used/half-used ingredients in a single SQLite transaction.
- **7-Day No-Repeat Recipe Suggestions**: Recommends 3 quick meals prioritizing expiring items while automatically avoiding dishes cooked in the last 7 days (supports any OpenAI-compatible API via `backend/.env`, plus a built-in local matcher).
- **Frequent Staples & Shelf-Life-Paced Grocery Planner**: Save your regular Aldi / Lidl / Tesco / Dunnes staples for one-click rebuy, generate 3/5/7-day shelf-life-paced shopping plans, check items off in-store, and import checked items straight into kitchen inventory.
- **Two-Layer Receipt & Price Book (€)**: Log supermarket receipt totals in 3 seconds to track 7-day/monthly spend by store, with an optional collapsible drawer to record key item prices and surface the lowest historical store price.
- **Calendar Reminders (`.ics`)**: Export an RFC 5545 `.ics` alert for any item so your phone reminds you even when the PC is off.
- **Editorial Print UI & Bilingual Toggle (EN / 中文)**: Risograph × hard-edge editorial aesthetic with instant language switching.

## Tech Stack

- **Frontend**: React 18, Vite, responsive Risograph × Editorial CSS
- **Backend**: FastAPI, Pydantic, SQLite (local) / PostgreSQL (cloud via `psycopg`), httpx, python-dotenv
- **Deployment**: Multi-stage Docker (`Dockerfile` + `render.yaml`) — single service serving both `/api/*` and the built React SPA

## Free Cloud Deployment (Render + Neon / Supabase)

1. Push this repository to GitHub.
2. Create a free PostgreSQL database on **Neon** (or **Supabase**) and copy its `DATABASE_URL` (`postgresql://...`).
3. On **Render**, click **New + → Blueprint** (or **Web Service** with Docker runtime), select your GitHub repo, and set these environment variables:
   - `DATABASE_URL`: your Neon/Supabase PostgreSQL connection string
   - `APP_PASSCODE`: your personal kitchen unlock passcode (keeps public visitors from editing your fridge)
   - `AI_API_KEY` *(optional)*: Gemini / OpenAI-compatible key for live AI recipes & grocery plans
4. Once live, open your `https://<app>.onrender.com` URL on your phone in Aldi / Lidl / Tesco / Dunnes and add it to your phone Home Screen.

## Local Setup (Windows PowerShell)

### 1. Backend (FastAPI + SQLite)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 2. Frontend (React + Vite)

Open a second PowerShell window:

```powershell
cd frontend
npm install
npm run dev
```

- **On your PC**: open `http://localhost:5173`
- **On your phone (same Wi-Fi)**: open the `Network: http://<your-pc-ip>:5173` URL printed by Vite. Vite automatically proxies `/api/*` requests to FastAPI on port `8000`, so phone and PC share the same SQLite database.

## Optional: Enable Live AI Recipes & Grocery Plans

1. Open `backend/.env`.
2. Fill in `AI_BASE_URL`, `AI_MODEL`, and `AI_API_KEY` (supports any OpenAI-compatible endpoint, including Google Gemini, OpenAI, or DeepSeek).
3. Restart `uvicorn`.

If `AI_API_KEY` is left blank, FridgeMate automatically runs with its built-in local matchers and provides a one-click prompt copy button.

## Food Safety Note

Built-in shelf-life presets are general reference defaults inspired by Irish/UK food safety guidance (e.g. FSAI / NHS). Always prioritize the printed Use-By date on supermarket packaging and check food condition before eating.
