import asyncio
import json
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from psycopg import AsyncConnection
from pydantic import BaseModel, ConfigDict

from app.agents.engine import AgentExecutionEngine
from app.agents.graph_builder import AgentGraphBuilder
from app.agents.reliability.approval import ApprovalDecision
from app.agents.reliability.checkpoint import (
    checkpoint_database_url,
    checkpoint_session,
)
from app.agents.reliability.identity import (
    authorize_agent_access,
    checkpoint_thread_id,
)
from app.agents.reliability.locking import ThreadBusyError
from app.agents.reliability.persistent_engine import persistent_agent_engine
from app.agents.schemas import (
    AgentExecutionRequest,
    AgentExecutionResponse,
)
from app.api.dependencies import AdminMembership, CurrentUser
from app.guardrails.engine import GuardrailViolation

router = APIRouter(
    prefix="/organizations/{organization_id}/agents",
    tags=["Agents"],
)


class ResumeRequest(ApprovalDecision):
    model_config = ConfigDict(extra="forbid")

    run_id: UUID


class ThreadSummary(BaseModel):
    thread_id: UUID


def identity(
    organization_id: UUID,
    user: CurrentUser,
) -> dict:

    return {
        "organization_id": str(organization_id),
        "user_id": str(user.id),
    }


def public_snapshot(snapshot) -> dict | None:

    state = snapshot.values

    if not state or not state.get("run_id"):
        return None

    # Input checkpoints can contain a new objective
    # with the previous run ID.
    if (snapshot.metadata or {}).get("source") in {
        "input",
        "update",
    }:
        return None

    result = AgentExecutionEngine._build_response(
        state,
        0.0,
    ).model_dump(mode="json")

    # Checkpoints do not persist end-to-end wall time.
    # Do not invent it.
    result["metrics"]["execution_latency_ms"] = None

    result["tools"] = [
        {
            key: tool.get(key)
            for key in (
                "execution_id",
                "tool_name",
                "agent_name",
                "success",
                "latency_ms",
                "reused",
            )
        }
        for tool in state.get("tool_results", [])
    ]

    result["next_nodes"] = list(snapshot.next)

    return result


async def snapshots(
    ids: dict,
    thread_id: UUID,
    *,
    history: bool = False,
) -> list[dict]:

    config = persistent_agent_engine.build_config(
        **ids,
        thread_id=str(thread_id),
    )

    async with checkpoint_session() as saver:
        graph = AgentGraphBuilder().build(
            checkpointer=saver,
        )

        results = []
        seen = set()

        async for snapshot in graph.aget_state_history(config):
            if not snapshot.values or not snapshot.values.get("run_id"):
                continue

            persistent_agent_engine.validate_identity(
                snapshot.values,
                **ids,
            )

            result = public_snapshot(snapshot)

            if result is None or result["run_id"] in seen:
                continue

            seen.add(result["run_id"])
            results.append(result)

            if not history or len(results) >= 50:
                break

        return results


@router.get(
    "/threads",
    response_model=list[ThreadSummary],
)
async def list_threads(
    organization_id: UUID,
    user: CurrentUser,
    membership: AdminMembership,
):

    prefix = (
        checkpoint_thread_id(
            **identity(organization_id, user),
            thread_id=str(UUID(int=0)),
        ).rsplit(":", 1)[0]
        + ":"
    )

    async with await AsyncConnection.connect(
        checkpoint_database_url(),
        autocommit=True,
    ) as conn:
        cursor = await conn.execute(
            "SELECT thread_id FROM checkpoints WHERE thread_id LIKE %s "
            "GROUP BY thread_id ORDER BY MAX(checkpoint_id) DESC LIMIT 100",
            (prefix + "%",),
        )

        rows = await cursor.fetchall()

    return [ThreadSummary(thread_id=UUID(row[0].removeprefix(prefix))) for row in rows]


@router.get("/threads/{thread_id}/runs")
async def list_runs(
    organization_id: UUID,
    thread_id: UUID,
    user: CurrentUser,
    membership: AdminMembership,
):

    return await snapshots(
        identity(organization_id, user),
        thread_id,
        history=True,
    )


@router.post(
    "/threads/{thread_id}/execute",
    response_model=AgentExecutionResponse,
)
async def execute(
    organization_id: UUID,
    thread_id: UUID,
    body: AgentExecutionRequest,
    user: CurrentUser,
    membership: AdminMembership,
):

    try:
        return await persistent_agent_engine.execute(
            body,
            **identity(organization_id, user),
            thread_id=str(thread_id),
        )

    except PermissionError as exc:
        raise HTTPException(
            status_code=403,
            detail="Agent access denied",
        ) from exc

    except GuardrailViolation as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except (ThreadBusyError, ValueError) as exc:
        raise HTTPException(
            status_code=409,
            detail="Thread cannot start another execution",
        ) from exc


@router.post(
    "/threads/{thread_id}/resume",
    response_model=AgentExecutionResponse,
)
async def resume(
    organization_id: UUID,
    thread_id: UUID,
    body: ResumeRequest,
    user: CurrentUser,
    membership: AdminMembership,
):

    try:
        return await persistent_agent_engine.resume(
            **identity(organization_id, user),
            thread_id=str(thread_id),
            decision=ApprovalDecision(
                decision=body.decision,
            ),
            expected_run_id=str(body.run_id),
        )

    except PermissionError as exc:
        raise HTTPException(
            status_code=403,
            detail="Agent access denied",
        ) from exc

    except (ThreadBusyError, ValueError) as exc:
        raise HTTPException(
            status_code=409,
            detail="Approval is stale or thread is busy",
        ) from exc


@router.get("/threads/{thread_id}/events")
async def events(
    organization_id: UUID,
    thread_id: UUID,
    request: Request,
    user: CurrentUser,
    membership: AdminMembership,
):

    ids = identity(
        organization_id,
        user,
    )

    async def stream():
        previous = None

        # Bounded connection lifetime;
        # clients reconnect with fresh credentials.
        for _ in range(15):
            if await request.is_disconnected():
                return

            try:
                await authorize_agent_access(**ids)

                rows = await snapshots(
                    ids,
                    thread_id,
                )

            except PermissionError:
                return

            data = json.dumps(rows[0] if rows else None)

            if data != previous:
                yield f"data: {data}\n\n"
                previous = data

            else:
                yield ": heartbeat\n\n"

            await asyncio.sleep(2)

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-store",
            "X-Accel-Buffering": "no",
        },
    )
