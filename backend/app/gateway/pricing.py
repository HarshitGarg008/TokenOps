import logging

from litellm import completion_cost
from litellm.exceptions import NotFoundError

logger = logging.getLogger(__name__)


def calculate_cost(response: dict) -> float | None:
    try:
        cost = completion_cost(completion_response=response)
        return round(float(cost), 10)

    except (ValueError, TypeError, KeyError, NotFoundError) as exc:
        logger.warning("Cost calculation failed: %s", type(exc).__name__)
        return None
