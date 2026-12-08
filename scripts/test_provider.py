import os

import httpx
from dotenv import load_dotenv

load_dotenv(override=True)

# Test Groq
groq_response = httpx.get(
    "https://api.groq.com/openai/v1/models",
    headers={
        "Authorization": f"Bearer {os.getenv('GROQ_API_KEY')}"
    },
    timeout=30,
)

print("Groq Status:", groq_response.status_code)

# Test Gemini
gemini_response = httpx.get(
    "https://generativelanguage.googleapis.com/v1beta/models",
    headers={
        "x-goog-api-key": os.getenv("GEMINI_API_KEY", "")
    },
    timeout=30,
)

print("Gemini Status:", gemini_response.status_code)
