import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

from app.agents.reliability.checkpoint import (
    initialize_checkpoint_storage,
)
from app.agents.reliability.idempotency import (
    initialize_operation_storage,
)
from app.api.v1.router import api_router
from app.core.config import settings
from app.core.redis import close_redis
from app.db.session import engine
from app.middleware.request_context import (
    RequestContextMiddleware,
)
from app.observability.logging import configure_logging
from app.observability.tracing import (
    configure_tracing,
    shutdown_tracing,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await initialize_checkpoint_storage()
        await initialize_operation_storage()

        yield

    finally:
        try:
            await close_redis()

        finally:
            if settings.OBSERVABILITY_ENABLED:
                await asyncio.to_thread(shutdown_tracing)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Agentic AI Gateway, Cost Intelligence and Enterprise Knowledge Platform"
    ),
    debug=settings.DEBUG,
    lifespan=lifespan,
)

app.add_middleware(RequestContextMiddleware)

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


if settings.OBSERVABILITY_ENABLED:
    configure_logging(settings.LOG_LEVEL)

    Instrumentator(
        should_group_status_codes=True,
        should_ignore_untemplated=True,
        excluded_handlers=[
            "/metrics",
            "/health",
        ],
    ).instrument(app).expose(
        app,
        endpoint="/metrics",
        include_in_schema=False,
    )

    configure_tracing(
        app=app,
        engine=engine,
    )
