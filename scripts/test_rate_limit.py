import asyncio
from getpass import getpass

import httpx


URL = "http://127.0.0.1:8000/api/v1/gateway/chat"

PAYLOAD = {
    "model": "fast-model",
    "messages": [
        {
            "role": "user",
            "content": "Explain Redis rate limiting.",
        }
    ],
    "temperature": 0,
    "max_tokens": 128,
}


async def main():

    api_key = getpass("Enter TokenOps API key: ").strip()

    headers = {
        "X-API-Key": api_key,
    }

    async with httpx.AsyncClient(timeout=120) as client:

        for index in range(7):

            response = await client.post(
                URL,
                json=PAYLOAD,
                headers=headers,
            )

            print(
                f"Request {index + 1} | "
                f"Status: {response.status_code} | "
                f"Remaining: "
                f"{response.headers.get('X-RateLimit-Remaining')} | "
                f"Retry After: "
                f"{response.headers.get('Retry-After')}"
            )

            if response.status_code == 200:

                print(
                    "Cache hit:",
                    response.json().get("cache_hit"),
                )


if __name__ == "__main__":
    asyncio.run(main())