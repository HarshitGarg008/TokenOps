from fastapi import APIRouter

from app.api.v1.endpoints import (
    agents,
    analytics,
    api_keys,
    auth,
    budgets,
    evaluations,
    gateway,
    knowledge,
    organizations,
    usage,
)

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router)
api_router.include_router(gateway.router)
api_router.include_router(usage.router)
api_router.include_router(analytics.router)
api_router.include_router(organizations.router)
api_router.include_router(api_keys.router)
api_router.include_router(budgets.router)
api_router.include_router(knowledge.router)
api_router.include_router(agents.router)
api_router.include_router(evaluations.router)

## Our available APIs are now:
## Method	Endpoint	            Purpose
## GET	    /	                    Application information
## GET	    /health	                Health check
## POST	    /api/v1/gateway/chat	LLM inference
## GET	    /api/v1/usage/logs	    Usage history
