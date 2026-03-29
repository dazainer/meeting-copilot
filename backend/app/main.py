import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.config import settings
from app.database import init_db, SessionLocal
from app.routers import meetings, search, actions

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="AI Meeting Intelligence Copilot",
    description="RAG-powered meeting transcript search and action item extraction",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(meetings.router)
app.include_router(search.router)
app.include_router(actions.router)


@app.get("/health")
def health_check():
    # Check database
    db_status = "ok"
    db_message = None
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
    except Exception as e:
        db_status = "error"
        db_message = str(e)

    # Check Ollama
    ollama_status = "ok"
    try:
        resp = httpx.get(f"{settings.ollama_base_url}/api/tags", timeout=5.0)
        resp.raise_for_status()
    except httpx.ConnectError:
        ollama_status = "unreachable"
    except httpx.HTTPError:
        ollama_status = "unreachable"

    # Check embedder model
    from app.services import embedder
    embedder_status = "loaded" if embedder._model is not None else "not_loaded"

    overall = "ok" if db_status == "ok" else "degraded"

    result = {
        "status": overall,
        "database": {"status": db_status},
        "ollama": {"status": ollama_status},
        "embedder": {"status": embedder_status},
    }
    if db_message:
        result["database"]["message"] = db_message

    return result
