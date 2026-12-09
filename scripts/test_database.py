import asyncio
import sys
from pathlib import Path

from sqlalchemy import text

ROOT_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT_DIR / "backend"))

from app.db.session import engine


async def test_connection():
    try:
        async with engine.connect() as connection:
            result = await connection.execute(text("SELECT version()"))

            print("Database connection successful!")
            print(result.scalar())

            result = await connection.execute(
                text("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
            )

            print("pgvector version:", result.scalar())

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(test_connection())
