"""FastAPI entrypoint for FridgeMate (API + optional passcode lock + static SPA hosting)."""

from contextlib import asynccontextmanager
import hmac
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .config import settings
from .database import init_db
from .routers import history, items, presets, prices, recipes, shopping, staples

FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
PUBLIC_API_PATHS = {"/api/health", "/api/auth/status", "/api/auth/verify"}


class PasscodeVerifyRequest(BaseModel):
    passcode: str


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="FridgeMate API",
    description="Shelf-life tracker, cooking history log, grocery planner, and receipt/price book tailored to Irish supermarkets (Aldi, Lidl, Tesco, Dunnes).",
    version="1.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def passcode_guard(request: Request, call_next):
    """Protect /api/* endpoints when APP_PASSCODE is set in environment variables."""
    if (
        settings.app_passcode
        and request.method != "OPTIONS"
        and request.url.path.startswith("/api/")
        and request.url.path not in PUBLIC_API_PATHS
    ):
        provided = (
            request.headers.get("x-fridge-passcode")
            or request.query_params.get("passcode")
            or ""
        ).strip()
        if not hmac.compare_digest(provided, settings.app_passcode):
            return JSONResponse(
                status_code=401,
                content={"detail": "Passcode required"},
            )
    return await call_next(request)


app.include_router(items.router)
app.include_router(presets.router)
app.include_router(recipes.router)
app.include_router(history.router)
app.include_router(shopping.router)
app.include_router(staples.router)
app.include_router(prices.router)


@app.get("/api/health")
def health_check() -> dict:
    return {
        "status": "ok",
        "database": "postgresql" if settings.is_postgres else "sqlite",
        "passcode_required": bool(settings.app_passcode),
        "ai_configured": bool(settings.ai_api_key),
        "ai_model": settings.ai_model if settings.ai_api_key else None,
    }


@app.get("/api/auth/status")
def auth_status() -> dict:
    return {"passcode_required": bool(settings.app_passcode)}


@app.post("/api/auth/verify")
def verify_passcode(payload: PasscodeVerifyRequest) -> dict:
    if not settings.app_passcode:
        return {"ok": True}
    if not hmac.compare_digest(payload.passcode.strip(), settings.app_passcode):
        raise HTTPException(status_code=401, detail="Invalid passcode")
    return {"ok": True}


# Serve built React frontend in single-service production deployments (e.g. Render / Docker)
if FRONTEND_DIST.is_dir():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API route not found")
        if full_path:
            candidate = (FRONTEND_DIST / full_path).resolve()
            if (
                candidate.is_file()
                and FRONTEND_DIST.resolve() in candidate.parents
            ):
                return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
