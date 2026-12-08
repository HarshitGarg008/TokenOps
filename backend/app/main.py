from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Agentic AI Gateway, Cost Intelligence and Enterprise Knowledge Platform"
    ),
    debug=settings.DEBUG,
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
