"""LADO RANI FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import events, jobs, mcp, media, projects, providers
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.db.base import Base
from app.db.session import engine

setup_logging()
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.storage_path
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="LADO RANI — Autonomous AI Video Recreation & Editing Studio",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router)
app.include_router(media.router)
app.include_router(jobs.router)
app.include_router(providers.router)
app.include_router(mcp.router)
app.include_router(events.router)


@app.get("/health")
def health_check() -> dict:
    return {"status": "ok", "app": settings.APP_NAME, "env": settings.APP_ENV}
