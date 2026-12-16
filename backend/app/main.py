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

from fastapi.responses import JSONResponse
from redis.asyncio import Redis
from sqlalchemy import text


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

@app.get("/ready", tags=["Health"])
async def readiness_check():
    checks = {
        "database": False,
        "redis": False,
    }

    try:
        async with asyncio.timeout(3):
            async with engine.connect() as connection:
                await connection.execute(text("SELECT 1"))

        checks["database"] = True

    except Exception:
        pass

    redis_client = Redis.from_url(
        settings.REDIS_URL,
        socket_connect_timeout=3,
        socket_timeout=3,
    )

    try:
        checks["redis"] = bool(await redis_client.ping())

    except Exception:
        pass

    finally:
        await redis_client.aclose()

    ready = all(checks.values())

    return JSONResponse(
        status_code=200 if ready else 503,
        content={
            "status": "ready" if ready else "not_ready",
            "checks": checks,
        },
    )
