import hashlib
import json
import logging
from uuid import UUID

from pydantic import ValidationError
from redis.exceptions import RedisError

from app.core.config import settings
from app.core.redis import redis_client
from app.schemas.gateway import ChatRequest, ChatResponse

logger = logging.getLogger(__name__)


class GatewayCache:
    PREFIX = "tokenops:llm-cache:v1"

    @staticmethod
    def is_cacheable(request: ChatRequest) -> bool:
        return settings.CACHE_ENABLED and request.temperature == 0

    def generate_key(
        self,
        request: ChatRequest,
        organization_id: UUID,
        team_id: UUID | None = None,
    ) -> str:

        payload = {
            "organization_id": str(organization_id),
            "team_id": str(team_id) if team_id else None,
            "request": request.model_dump(mode="json"),
        }

        serialized = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )

        fingerprint = hashlib.sha256(serialized.encode("utf-8")).hexdigest()

        return f"{self.PREFIX}:{fingerprint}"

    async def get(
        self,
        key: str,
    ) -> ChatResponse | None:

        try:
            cached = await redis_client.get(key)

            if cached is None:
                return None

            return ChatResponse.model_validate_json(cached)

        except (RedisError, ValidationError):
            logger.warning("Cache lookup failed")
            return None

    async def set(
        self,
        key: str,
        response: ChatResponse,
    ) -> None:

        try:
            await redis_client.set(
                key,
                response.model_dump_json(),
                ex=settings.CACHE_TTL_SECONDS,
            )

        except RedisError:
            logger.warning("Cache write failed")


gateway_cache = GatewayCache()
