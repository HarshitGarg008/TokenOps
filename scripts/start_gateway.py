import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Define the project root directory first
ROOT_DIR = Path(__file__).resolve().parents[1]

# Load environment variables
load_dotenv(ROOT_DIR / ".env", override=True)

# Prevent SQLAlchemy's database URL from interfering with LiteLLM
os.environ.pop("DATABASE_URL", None)

required_keys = [
    "GROQ_API_KEY",
    "GEMINI_API_KEY",
    "LITELLM_MASTER_KEY",
]

for key in required_keys:
    value = os.getenv(key)

    if not value:
        raise RuntimeError(f"{key} is missing")

    print(f"{key}: Loaded ({len(value)} characters)", flush=True)

print("Starting TokenOps LiteLLM Gateway...", flush=True)

litellm_executable = Path(sys.executable).parent / "litellm"

os.execv(
    str(litellm_executable),
    [
        str(litellm_executable),
        "--config",
        str(ROOT_DIR / "infrastructure/litellm/config.yaml"),
        "--host",
        "127.0.0.1",
        "--port",
        "4000",
    ],
)
