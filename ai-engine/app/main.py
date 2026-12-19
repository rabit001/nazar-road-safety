from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.analytics.event_repository import DatabaseUnavailableError, RiskEventRepository
from app.api.events import get_event_repository, router as events_router
from app.api.videos import router as videos_router
from app.db.mongo import get_mongo_manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    manager = get_mongo_manager()
    try:
        manager.connect()
    except DatabaseUnavailableError:
        pass
    try:
        yield
    finally:
        manager.close()


app = FastAPI(
    title="NAZAR AI Engine",
    description=(
        "AI-powered road safety and near-miss detection system. "
        "Note: Risk endpoints expose prototype image-space risk estimates, "
        "not a validated accident-prediction system."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(events_router)
app.include_router(videos_router)


@app.get("/")
def home():
    return {
        "project": "NAZAR",
        "status": "running",
        "version": "0.1.0",
    }


@app.get("/api/health")
def health():
    manager = get_mongo_manager()
    if manager.is_configured:
        db_status = "connected" if manager.ping() else "unavailable"
    else:
        db_status = "connected"

    return {
        "status": "healthy",
        "service": "nazar-ai-engine",
        "database": db_status,
    }
