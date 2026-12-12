import os
import shutil
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]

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

    print(
        f"{key}: Loaded ({len(value)} characters)",
        flush=True,
    )

# Dynamically locate LiteLLM
litellm_executable = shutil.which("litellm")

if litellm_executable is None:
    raise RuntimeError(
        "LiteLLM executable not found. "
        "Run: uv add 'litellm[proxy]'"
    )

config_path = ROOT_DIR / "infrastructure/litellm/config.yaml"

if not config_path.is_file():
    raise FileNotFoundError(
        f"LiteLLM configuration not found: {config_path}"
    )

print(f"LiteLLM executable: {litellm_executable}", flush=True)
print(f"Configuration: {config_path}", flush=True)
print("Starting TokenOps LiteLLM Gateway...", flush=True)

os.execv(
    litellm_executable,
    [
        litellm_executable,
        "--config",
        str(config_path),
        "--host",
        "127.0.0.1",
        "--port",
        "4000",
    ],
)