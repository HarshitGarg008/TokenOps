import logging
import time
import uuid

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.gateway.cache import gateway_cache
from app.gateway.client import gateway_client
from app.gateway.pricing import calculate_cost, resolve_model
from app.schemas.gateway import (
    ChatRequest,
    ChatResponse,
    TokenUsage,
)
from app.schemas.usage import UsageCreate
from app.services.usage_service import usage_service

logger = logging.getLogger(__name__)


class GatewayService:
    async def chat(
        self,
        request: ChatRequest,
        db: AsyncSession,
        *,
        organization_id: uuid.UUID,
        team_id: uuid.UUID | None = None,
    ) -> ChatResponse:

        request_id = uuid.uuid4()

        start = time.perf_counter()

        cache_key = None

        # ==========================================
        # 1. CHECK REDIS CACHE
        # ==========================================

        if gateway_cache.is_cacheable(request):
            cache_key = gateway_cache.generate_key(
                request=request,
                organization_id=organization_id,
                team_id=team_id,
            )

            cached_response = await gateway_cache.get(cache_key)

            if cached_response is not None:
                latency_ms = round(
                    (time.perf_counter() - start) * 1000,
                    2,
                )

                logger.info(
                    "Cache HIT for request %s",
                    request_id,
                )

                response = cached_response.model_copy(
                    update={
                        "request_id": str(request_id),
                        "latency_ms": latency_ms,
                        "estimated_cost_usd": 0.0,
                        "cache_hit": True,
                    }
                )

                # Record cache-hit usage.
                # No new provider tokens or inference cost.

                usage_data = UsageCreate(
                    request_id=request_id,
                    organization_id=organization_id,
                    team_id=team_id,
                    requested_model=response.requested_model,
                    actual_model=response.actual_model,
                    provider=None,
                    prompt_tokens=0,
                    completion_tokens=0,
                    total_tokens=0,
                    cost_usd=0,
                    latency_ms=latency_ms,
                    status="success",
                    cache_hit=True,
                )

                try:
                    await usage_service.record_usage(
                        db=db,
                        usage=usage_data,
                    )

                except SQLAlchemyError:
                    logger.exception(
                        "Failed to persist cached usage for request %s",
                        request_id,
                    )

                return response

            logger.info(
                "Cache MISS for request %s",
                request_id,
            )

        # ==========================================
        # 2. CALL LITELLM GATEWAY
        # ==========================================

        response = await gateway_client.chat_completion(request.model_dump())

        latency_ms = round(
            (time.perf_counter() - start) * 1000,
            2,
        )

        usage = response["usage"]

        actual_model = resolve_model(response["model"])

        cost = calculate_cost(response)

        provider = actual_model.split("/", 1)[0] if "/" in actual_model else None

        # ==========================================
        # 3. RECORD PROVIDER USAGE
        # ==========================================

        usage_data = UsageCreate(
            request_id=request_id,
            organization_id=organization_id,
            team_id=team_id,
            requested_model=request.model,
            actual_model=actual_model,
            provider=provider,
            prompt_tokens=usage["prompt_tokens"],
            completion_tokens=usage["completion_tokens"],
            total_tokens=usage["total_tokens"],
            cost_usd=cost,
            latency_ms=latency_ms,
            status="success",
            cache_hit=False,
        )

        try:
            await usage_service.record_usage(
                db=db,
                usage=usage_data,
            )

        except SQLAlchemyError:
            logger.exception(
                "Failed to persist usage for request %s",
                request_id,
            )

        # ==========================================
        # 4. BUILD FINAL RESPONSE
        # ==========================================

        chat_response = ChatResponse(
            request_id=str(request_id),
            requested_model=request.model,
            actual_model=actual_model,
            content=response["choices"][0]["message"]["content"],
            usage=TokenUsage(
                prompt_tokens=usage["prompt_tokens"],
                completion_tokens=usage["completion_tokens"],
                total_tokens=usage["total_tokens"],
            ),
            latency_ms=latency_ms,
            estimated_cost_usd=(float(cost) if cost is not None else None),
            cache_hit=False,
        )

        # ==========================================
        # 5. STORE SUCCESSFUL RESPONSE IN REDIS
        # ==========================================

        if cache_key is not None:
            await gateway_cache.set(
                cache_key,
                chat_response,
            )

        return chat_response


gateway_service = GatewayService()
