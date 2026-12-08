import time
import uuid

from app.gateway.client import gateway_client
from app.gateway.pricing import calculate_cost
from app.schemas.gateway import (
    ChatRequest,
    ChatResponse,
    TokenUsage,
)


class GatewayService:
    async def chat(
        self,
        request: ChatRequest,
    ) -> ChatResponse:

        request_id = str(uuid.uuid4())

        start_time = time.perf_counter()

        response = await gateway_client.chat_completion(request.model_dump())

        latency_ms = (time.perf_counter() - start_time) * 1000

        usage = response["usage"]

        return ChatResponse(
            request_id=request_id,
            requested_model=request.model,
            actual_model=response["model"],
            content=response["choices"][0]["message"]["content"],
            usage=TokenUsage(
                prompt_tokens=usage["prompt_tokens"],
                completion_tokens=usage["completion_tokens"],
                total_tokens=usage["total_tokens"],
            ),
            latency_ms=round(latency_ms, 2),
            estimated_cost_usd=calculate_cost(response),
        )


gateway_service = GatewayService()

# This service is responsible for our business logic:
# This service is responsible for our business logic:
# - Generate unique request IDs.
# - Send requests through LiteLLM.
# - Extract token usage.
# - Identify the returned model.
# - Measure latency.
# - Calculate estimated cost.
