from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.redis import close_redis

from app.agents.reliability.checkpoint import (
    initialize_checkpoint_storage,
)
from app.agents.reliability.idempotency import (
    initialize_operation_storage,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    try:
        await initialize_checkpoint_storage()
        await initialize_operation_storage()
        yield
    finally:
        # Shutdown
        await close_redis()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Agentic AI Gateway, Cost Intelligence and Enterprise Knowledge Platform"
    ),
    debug=settings.DEBUG,
    lifespan=lifespan,
)

app.include_router(api_router)


@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Welcome to TokenOps",
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
    }


@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }
