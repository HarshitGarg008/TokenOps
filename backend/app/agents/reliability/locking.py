from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from hashlib import sha256

from psycopg import AsyncConnection

from app.agents.reliability.checkpoint import (
    checkpoint_database_url,
)


class ThreadBusyError(RuntimeError):
    """Another execution is currently using this thread."""


def thread_lock_key(thread_id: str) -> int:
    digest = sha256(thread_id.encode("utf-8")).digest()

    return int.from_bytes(
        digest[:8],
        byteorder="big",
        signed=True,
    )


@asynccontextmanager
async def acquire_thread_lock(
    thread_id: str,
) -> AsyncIterator[None]:

    key = thread_lock_key(thread_id)

    async with await AsyncConnection.connect(
        checkpoint_database_url(),
        autocommit=True,
    ) as connection:
        cursor = await connection.execute(
            "SELECT pg_try_advisory_lock(%s)",
            (key,),
        )

        row = await cursor.fetchone()

        if not row or not row[0]:
            raise ThreadBusyError("Another execution is using this thread")

        try:
            yield

        finally:
            await connection.execute(
                "SELECT pg_advisory_unlock(%s)",
                (key,),
            )
