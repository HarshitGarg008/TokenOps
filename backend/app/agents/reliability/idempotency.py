import json
from collections.abc import Awaitable, Callable
from hashlib import sha256

from psycopg import AsyncConnection
from psycopg.types.json import Jsonb

from app.agents.reliability.checkpoint import (
    checkpoint_database_url,
)


class OperationUncertainError(RuntimeError):
    """Operation may already have executed."""


def build_operation_key(
    *,
    organization_id: str,
    user_id: str,
    run_id: str,
    operation: str,
    payload: dict,
) -> str:
    data = json.dumps(
        {
            "organization_id": organization_id,
            "user_id": user_id,
            "run_id": run_id,
            "operation": operation,
            "payload": payload,
        },
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )

    return sha256(data.encode("utf-8")).hexdigest()


async def initialize_operation_storage() -> None:
    async with await AsyncConnection.connect(
        checkpoint_database_url(),
        autocommit=True,
    ) as connection:
        await connection.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_operations (
                operation_key TEXT PRIMARY KEY,
                status TEXT NOT NULL CHECK (
                    status IN (
                        'running',
                        'completed',
                        'uncertain'
                    )
                ),
                response JSONB,
                created_at TIMESTAMPTZ NOT NULL
                    DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL
                    DEFAULT NOW()
            )
            """
        )


class OperationLedger:
    async def execute(
        self,
        *,
        operation_key: str,
        operation: Callable[[], Awaitable[dict]],
    ) -> dict:

        async with await AsyncConnection.connect(
            checkpoint_database_url(),
            autocommit=True,
        ) as connection:
            cursor = await connection.execute(
                """
                INSERT INTO agent_operations (
                    operation_key,
                    status
                )
                VALUES (%s, 'running')
                ON CONFLICT DO NOTHING
                RETURNING operation_key
                """,
                (operation_key,),
            )

            reserved = await cursor.fetchone()

            if reserved is None:
                cursor = await connection.execute(
                    """
                    SELECT status, response
                    FROM agent_operations
                    WHERE operation_key = %s
                    """,
                    (operation_key,),
                )

                existing = await cursor.fetchone()

                if existing and existing[0] == "completed":
                    return existing[1]

                raise OperationUncertainError(
                    "Operation already started. Automatic replay blocked."
                )

            try:
                response = await operation()

                await connection.execute(
                    """
                    UPDATE agent_operations
                    SET status = 'completed',
                        response = %s,
                        updated_at = NOW()
                    WHERE operation_key = %s
                    """,
                    (Jsonb(response), operation_key),
                )

                return response

            except Exception:
                await connection.execute(
                    """
                    UPDATE agent_operations
                    SET status = 'uncertain',
                        updated_at = NOW()
                    WHERE operation_key = %s
                    """,
                    (operation_key,),
                )

                raise


operation_ledger = OperationLedger()
