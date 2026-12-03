# FridgeMate

A full-stack shelf-life tracker, cooking history log, and grocery planner built for everyday shopping in Ireland (Lidl, Tesco, Dunnes) and home-cooked leftovers.

## Features

- **Three Storage Zones & Three States**: Track items across **Fridge**, **Freezer**, and **Pantry** in **Unopened (Sealed)**, **Opened / Half-Used**, and **Cooked Dish** states.
- **Irish Retail Sealed vs. Opened Presets**: Separate shelf-life defaults for unopened supermarket packaging and stricter post-opening fridge days.
- **Smart State Transitions**:
  - One-click **Mark Opened / Half** automatically tightens the expiry date to the shorter post-opening shelf life (never exceeding the original Use-By date).
  - One-click **Move to Freezer** shifts the item to the freezer and extends its shelf life.
- **One-Stop Cooked Dish & History Logging**: Log a cooked dish (with or without leftovers), automatically save it to **Cooking History**, and update used/half-used ingredients in a single SQLite transaction.
- **7-Day No-Repeat Recipe Suggestions**: Recommends 3 quick meals prioritizing expiring items while automatically avoiding dishes cooked in the last 7 days (supports any OpenAI-compatible API via `backend/.env`, plus a built-in local matcher).
- **Shelf-Life-Paced Grocery Planner & One-Click Fridge Import**: Plan 3, 5, or 7-day shops that put perishable greens/fish on Day 1–2 and longer-keeping items later, skip ingredients already in your kitchen, check items off in-store, and import checked items straight into kitchen inventory.
- **Calendar Reminders (`.ics`)**: Export an RFC 5545 `.ics` alert for any item so your phone reminds you even when the PC is off.
- **Bilingual UI (EN / 中文)**: Instant language toggle in the header.

## Tech Stack

- **Frontend**: React 18, Vite, responsive CSS
- **Backend**: FastAPI, Pydantic, SQLite, httpx, python-dotenv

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
