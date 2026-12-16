import httpx

from app.core.config import settings
from app.observability.instrumentation import observe


class GatewayClient:
    def __init__(self):
        self.base_url = settings.LITELLM_BASE_URL

        self.headers = {
            "Authorization": (f"Bearer {settings.LITELLM_MASTER_KEY}"),
            "Content-Type": "application/json",
        }

        self.timeout = settings.GATEWAY_TIMEOUT

    @observe("gateway.provider")
    async def chat_completion(self, payload: dict) -> dict:

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/v1/chat/completions",
                headers=self.headers,
                json=payload,
            )

            response.raise_for_status()

            return response.json()


gateway_client = GatewayClient()
