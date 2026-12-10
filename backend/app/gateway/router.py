import logging
import re
from dataclasses import dataclass

from app.core.config import settings
from app.schemas.gateway import ChatRequest

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RoutingDecision:
    requested_model: str
    selected_model: str
    reason: str


class ModelRouter:
    COMPLEX_KEYWORDS = (
        "system design",
        "distributed system",
        "architecture",
        "fault tolerance",
        "step by step",
        "debug",
        "optimize",
        "algorithm",
        "complexity",
        "reasoning",
        "compare and contrast",
        "root cause",
        "security analysis",
        "trade-offs",
        "design a",
        "prove",
    )

    def route(
        self,
        request: ChatRequest,
    ) -> RoutingDecision:

        # 1. Respect explicit model selection.

        if request.model != "auto":
            return RoutingDecision(
                requested_model=request.model,
                selected_model=request.model,
                reason="explicit_model_selection",
            )

        # 2. Fall back to fast-model if routing is disabled.

        if not settings.AUTO_ROUTING_ENABLED:
            return RoutingDecision(
                requested_model="auto",
                selected_model="fast-model",
                reason="auto_routing_disabled",
            )

        # 3. Measure the complete conversation.

        input_chars = sum(len(message.content) for message in request.messages)

        # Analyze user messages for complexity signals.

        user_content = " ".join(
            message.content for message in request.messages if message.role == "user"
        ).lower()

        # 4. Long-context requests.

        if input_chars >= settings.ROUTING_LONG_INPUT_CHARS:
            return RoutingDecision(
                requested_model="auto",
                selected_model="gemini-model",
                reason="long_context_request",
            )

        # 5. Complex reasoning requests.

        for keyword in self.COMPLEX_KEYWORDS:
            if re.search(
                rf"\b{re.escape(keyword)}\b",
                user_content,
            ):
                return RoutingDecision(
                    requested_model="auto",
                    selected_model="smart-model",
                    reason=f"complexity_keyword:{keyword}",
                )

        # 6. Large input.

        if input_chars >= settings.ROUTING_COMPLEX_INPUT_CHARS:
            return RoutingDecision(
                requested_model="auto",
                selected_model="smart-model",
                reason="complex_input_length",
            )

        # 7. Large output requirement.

        if (
            request.max_tokens is not None
            and request.max_tokens >= settings.ROUTING_COMPLEX_OUTPUT_TOKENS
        ):
            return RoutingDecision(
                requested_model="auto",
                selected_model="smart-model",
                reason="large_output_requirement",
            )

        # 8. Default to the lightweight model.

        return RoutingDecision(
            requested_model="auto",
            selected_model="fast-model",
            reason="simple_request",
        )


model_router = ModelRouter()
