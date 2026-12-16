import logging
import time
import uuid

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.gateway.cache import gateway_cache
from app.gateway.client import gateway_client
from app.gateway.pricing import (
    calculate_cost,
    resolve_model,
    resolve_provider,
)
from app.gateway.router import model_router
from app.guardrails.engine import (
    GuardrailViolation,
    guardrail_engine,
)
from app.observability.instrumentation import observe
from app.schemas.gateway import (
    ChatRequest,
    ChatResponse,
    TokenUsage,
)
from app.schemas.usage import UsageCreate
from app.services.budget_service import budget_service
from app.services.usage_service import usage_service

logger = logging.getLogger(__name__)


class GatewayService:
    @observe("gateway.chat")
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

        # ==========================================
        # 0. INPUT GUARDRAILS
        # ==========================================

        total_length = sum(len(message.content) for message in request.messages)

        if total_length > guardrail_engine.MAX_INPUT_LENGTH:
            raise GuardrailViolation(
                "Total request length exceeds the permitted limit."
            )

        request = request.model_copy(
            update={
                "messages": [
                    message.model_copy(
                        update={
                            "content": guardrail_engine.validate_input(message.content)
                        }
                    )
                    for message in request.messages
                ]
            }
        )

        # ==========================================
        # 1. INTELLIGENT MODEL ROUTING
        # ==========================================

        routing = model_router.route(request)

        logger.info(
            "Routing request %s: %s -> %s | reason=%s",
            request_id,
            routing.requested_model,
            routing.selected_model,
            routing.reason,
        )

        # Preserve the original request.
        # Only replace the model sent to LiteLLM.

        routed_request = request.model_copy(
            update={
                "model": routing.selected_model,
            }
        )

        # ==========================================
        # 2. CHECK REDIS CACHE
        # ==========================================

        cache_key = None

        if gateway_cache.is_cacheable(routed_request):
            cache_key = gateway_cache.generate_key(
                request=routed_request,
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
                        "requested_model": routing.requested_model,
                        "selected_model": routing.selected_model,
                        "routing_reason": routing.reason,
                        "latency_ms": latency_ms,
                        "estimated_cost_usd": 0.0,
                        "cache_hit": True,
                    }
                )

                usage_data = UsageCreate(
                    request_id=request_id,
                    organization_id=organization_id,
                    team_id=team_id,
                    requested_model=routing.requested_model,
                    selected_model=routing.selected_model,
                    routing_reason=routing.reason,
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

                await self._record_usage(
                    db=db,
                    usage=usage_data,
                )

                return response

            logger.info(
                "Cache MISS for request %s",
                request_id,
            )

        # ==========================================
        # 3. ENFORCE ORGANIZATION BUDGET
        # ==========================================

        await budget_service.enforce_budget(
            db=db,
            organization_id=organization_id,
        )

        # ==========================================
        # 4. CALL LITELLM GATEWAY
        # ==========================================

        response = await gateway_client.chat_completion(routed_request.model_dump())

        latency_ms = round(
            (time.perf_counter() - start) * 1000,
            2,
        )

        usage = response["usage"]

        actual_model = resolve_model(response["model"])

        cost = calculate_cost(response)

        provider = resolve_provider(actual_model)

        # ==========================================
        # 5. RECORD PROVIDER USAGE
        # ==========================================

        usage_data = UsageCreate(
            request_id=request_id,
            organization_id=organization_id,
            team_id=team_id,
            requested_model=routing.requested_model,
            selected_model=routing.selected_model,
            routing_reason=routing.reason,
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

        await self._record_usage(
            db=db,
            usage=usage_data,
        )

        # ==========================================
        # 6. BUILD FINAL RESPONSE
        # ==========================================

        chat_response = ChatResponse(
            request_id=str(request_id),
            requested_model=routing.requested_model,
            selected_model=routing.selected_model,
            routing_reason=routing.reason,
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
        # 7. STORE SUCCESSFUL RESPONSE IN REDIS
        # ==========================================

        if cache_key is not None:
            await gateway_cache.set(
                cache_key,
                chat_response,
            )

        return chat_response

    # ==============================================
    # 8. FAIL-OPEN USAGE PERSISTENCE
    # ==============================================

    async def _record_usage(
        self,
        db: AsyncSession,
        usage: UsageCreate,
    ) -> None:

        try:
            await usage_service.record_usage(
                db=db,
                usage=usage,
            )

        except SQLAlchemyError:
            logger.exception(
                "Failed to persist usage for request %s",
                usage.request_id,
            )


gateway_service = GatewayService()
