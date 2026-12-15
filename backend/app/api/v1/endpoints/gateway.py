import logging
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import RateLimitedAPIKey
from app.db.session import get_db
from app.guardrails.engine import GuardrailViolation
from app.schemas.gateway import ChatRequest, ChatResponse
from app.services.budget_service import (
    BudgetExceededError,
    BudgetPricingUnavailableError,
)
from app.services.gateway_service import gateway_service

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/gateway",
    tags=["LLM Gateway"],
)


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    api_key: RateLimitedAPIKey,
) -> ChatResponse:

    try:
        return await gateway_service.chat(  ## The gateway will now reject requests without a valid API key before contacting LiteLLM.
            request=request,
            db=db,
            organization_id=api_key.organization_id,
            team_id=api_key.team_id,
        )
    except BudgetExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=str(exc),
        ) from exc

    except BudgetPricingUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    except httpx.TimeoutException as exc:
        logger.warning("Gateway request timed out")

        raise HTTPException(
            status_code=504,
            detail="LLM gateway request timed out",
        ) from exc

    except httpx.HTTPStatusError as exc:
        upstream_status = exc.response.status_code

        logger.warning(
            "Gateway failed with status %s",
            upstream_status,
        )

        status_code = upstream_status if upstream_status in (400, 429) else 502

        raise HTTPException(
            status_code=status_code,
            detail="LLM gateway rejected or failed the request",
        ) from exc

    except httpx.RequestError as exc:
        logger.error(
            "Gateway connection failed: %s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=503,
            detail="LLM gateway unavailable",
        ) from exc

    except GuardrailViolation as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc
