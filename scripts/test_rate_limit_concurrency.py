import asyncio
from uuid import uuid4

from app.core.config import settings
from app.core.rate_limiter import rate_limiter
from app.core.redis import redis_client


async def main():

    if not settings.RATE_LIMIT_ENABLED:
        raise RuntimeError("Rate limiting is disabled")

    api_key_id = uuid4()

    limit = settings.RATE_LIMIT_REQUESTS

    total_requests = limit + 20

    key = rate_limiter.generate_key(api_key_id)

    semaphore = asyncio.Semaphore(10)

    async def send_request():

        async with semaphore:

            return await rate_limiter.check(
                api_key_id
            )

    try:

        results = await asyncio.gather(
            *[
                send_request()
                for _ in range(total_requests)
            ]
        )

        allowed = sum(
            result.allowed
            for result in results
        )

        rejected = total_requests - allowed

        print(f"Total requests: {total_requests}")
        print(f"Configured limit: {limit}")
        print(f"Allowed: {allowed}")
        print(f"Rejected: {rejected}")

        assert allowed == limit
        assert rejected == total_requests - limit

        print("Concurrency test PASSED")

    finally:

        await redis_client.delete(key)

        await redis_client.aclose()


if __name__ == "__main__":
    asyncio.run(main())