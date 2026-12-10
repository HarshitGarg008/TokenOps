## With Lua, Redis executes the entire script atomically without another client's commands interleaving.

import logging
from dataclasses import dataclass
from uuid import UUID

from redis.exceptions import RedisError

from app.core.config import settings
from app.core.redis import redis_client

logger = logging.getLogger(__name__)


RATE_LIMIT_SCRIPT = """
local current = redis.call("INCR", KEYS[1])

if current == 1 then
    redis.call("EXPIRE", KEYS[1], ARGV[1])
end

local ttl = redis.call("TTL", KEYS[1])

if ttl < 0 then
    redis.call("EXPIRE", KEYS[1], ARGV[1])
    ttl = tonumber(ARGV[1])
end

return {current, ttl}
"""


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    limit: int
    remaining: int
    retry_after: int


class RateLimiterUnavailableError(Exception):
    pass


class RateLimiter:
    PREFIX = "tokenops:rate-limit:v1"

    @staticmethod
    def generate_key(api_key_id: UUID) -> str:
        return f"{RateLimiter.PREFIX}:{api_key_id}"

    async def check(
        self,
        api_key_id: UUID,
    ) -> RateLimitResult:

        limit = settings.RATE_LIMIT_REQUESTS
        window = settings.RATE_LIMIT_WINDOW_SECONDS

        if not settings.RATE_LIMIT_ENABLED:
            return RateLimitResult(
                allowed=True,
                limit=limit,
                remaining=limit,
                retry_after=0,
            )

        key = self.generate_key(api_key_id)

        try:
            result = await redis_client.eval(
                RATE_LIMIT_SCRIPT,
                1,
                key,
                window,
            )

            current = int(result[0])
            ttl = int(result[1])

        except RedisError as exc:
            logger.exception(
                "Rate limiter unavailable for API key %s",
                api_key_id,
            )

            raise RateLimiterUnavailableError(
                "Rate limiting service unavailable"
            ) from exc

        return RateLimitResult(
            allowed=current <= limit,
            limit=limit,
            remaining=max(0, limit - current),
            retry_after=max(1, ttl),
        )


rate_limiter = RateLimiter()
