## This creates a reusable asynchronous Redis client with connection pooling.
## We don't want to create a new Redis connection for every gateway request.
from redis.asyncio import Redis

from app.core.config import settings

redis_client = Redis.from_url(
    settings.REDIS_URL,
    encoding="utf-8",
    decode_responses=True,
    socket_connect_timeout=2,
    socket_timeout=2,
    max_connections=20,
)


async def close_redis() -> None:
    await redis_client.aclose()
