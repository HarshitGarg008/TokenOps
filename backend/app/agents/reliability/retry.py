import asyncio
import random
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

import httpx


@dataclass(frozen=True)
class RetryPolicy:
    max_retries: int = 3
    initial_delay: float = 0.5
    max_delay: float = 8.0
    multiplier: float = 2.0

    def __post_init__(self):
        if not 0 <= self.max_retries <= 5:
            raise ValueError("Invalid retry limit")

        if self.initial_delay <= 0:
            raise ValueError("Invalid initial delay")

        if self.max_delay < self.initial_delay:
            raise ValueError("Invalid maximum delay")

        if self.multiplier < 1:
            raise ValueError("Invalid retry multiplier")


def is_retryable(exc: Exception) -> bool:
    if isinstance(
        exc,
        (
            httpx.ConnectError,
            httpx.ConnectTimeout,
        ),
    ):
        return True

    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in {
            429,
            502,
            503,
            504,
        }

    return False


def is_safe_gateway_retry(exc: Exception) -> bool:
    """
    Conservative retry policy for billable gateway calls.

    Avoid retrying requests when the upstream provider
    may already have processed them.
    """
    return isinstance(
        exc,
        (
            httpx.ConnectError,
            httpx.ConnectTimeout,
        ),
    )


async def execute_with_retry[T](
    operation: Callable[[], Awaitable[T]],
    *,
    policy: RetryPolicy,
    on_retry: Callable[[int], None] | None = None,
    classifier: Callable[[Exception], bool] = is_retryable,
) -> T:

    for attempt in range(policy.max_retries + 1):
        try:
            return await operation()

        except Exception as exc:
            if not classifier(exc) or attempt >= policy.max_retries:
                raise

            delay = min(
                policy.initial_delay * policy.multiplier**attempt,
                policy.max_delay,
            )

            delay = min(
                delay + random.uniform(0, delay * 0.1),
                policy.max_delay,
            )

            if on_retry is not None:
                on_retry(attempt + 1)

            await asyncio.sleep(delay)

    raise RuntimeError("Retry execution exhausted")
