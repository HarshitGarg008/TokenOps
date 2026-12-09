import logging
from decimal import Decimal, InvalidOperation

from litellm import ModelResponse, completion_cost
from litellm.exceptions import BadRequestError, NotFoundError

logger = logging.getLogger(__name__)

MODEL_MAPPING = {
    "fast-model": "groq/llama-3.1-8b-instant",
    "smart-model": "groq/llama-3.3-70b-versatile",
    "gemini-model": "gemini/gemini-2.5-flash",
}


def resolve_model(model: str) -> str:
    return MODEL_MAPPING.get(model, model)


def calculate_cost(response: dict) -> Decimal | None:
    try:
        model = resolve_model(response["model"])

        model_response = ModelResponse(
            **{
                **response,
                "model": model,
            }
        )

        cost = completion_cost(
            completion_response=model_response,
            model=model,
        )

        return Decimal(str(cost)).quantize(Decimal("0.0000000001"))

    except (
        BadRequestError,
        NotFoundError,
        ValueError,
        TypeError,
        KeyError,
        InvalidOperation,
    ) as exc:
        logger.warning(
            "Cost calculation failed for model %s: %s",
            response.get("model"),
            type(exc).__name__,
        )

        return None
