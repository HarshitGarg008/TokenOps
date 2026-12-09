import os

import httpx
from dotenv import load_dotenv

load_dotenv()

response = httpx.post(
    "http://127.0.0.1:4000/v1/chat/completions",
    headers={
        "Authorization": f"Bearer {os.environ['LITELLM_MASTER_KEY']}",
        "Content-Type": "application/json",
    },
    json={
        "model": "fast-model",
        "messages": [
            {
                "role": "user",
                "content": "Hello, how are you?",
            }
        ],
        "max_tokens": 100,
    },
    timeout=90,
)

print("Status Code:", response.status_code)
print("Response:", response.text)
