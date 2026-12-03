"""FastAPI entrypoint for FridgeMate."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import init_db
from .routers import history, items, presets, prices, recipes, shopping, staples


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="FridgeMate API",
    description="Shelf-life tracker, cooking history log, and Ireland grocery planner tailored to Lidl, Tesco, Dunnes, and home-cooked leftovers.",
    version="1.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
        "ai_configured": bool(settings.ai_api_key),
        "ai_model": settings.ai_model if settings.ai_api_key else None,
    }
