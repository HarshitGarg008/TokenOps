import httpx
from fastapi import APIRouter, HTTPException

from app.schemas.gateway import ChatRequest, ChatResponse
from app.services.gateway_service import gateway_service

router = APIRouter(
    prefix="/gateway",
    tags=["LLM Gateway"],
)


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):

    try:
        return await gateway_service.chat(request)

    except httpx.TimeoutException as exc:
        raise HTTPException(
            status_code=504,
            detail="LLM gateway request timed out",
        ) from exc

    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code

        raise HTTPException(
            status_code=status if status in (400, 429) else 502,
            detail="LLM gateway rejected or failed the request",
        ) from exc

    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=503,
            detail="LLM gateway is unavailable",
        ) from exc
