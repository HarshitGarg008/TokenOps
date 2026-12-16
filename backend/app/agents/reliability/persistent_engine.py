from time import perf_counter
from uuid import UUID, uuid4

from langgraph.types import Command, Overwrite

from app.agents.engine import AgentExecutionEngine
from app.agents.graph_builder import AgentGraphBuilder
from app.agents.reliability.approval import ApprovalDecision
from app.agents.reliability.checkpoint import checkpoint_session
from app.agents.reliability.identity import (
    authorize_agent_access,
    checkpoint_thread_id,
)
from app.agents.reliability.locking import acquire_thread_lock
from app.agents.reliability.memory import (
    build_conversation_history,
)
from app.agents.schemas import (
    AgentExecutionRequest,
    AgentExecutionResponse,
)
from app.guardrails.engine import guardrail_engine
from app.observability.instrumentation import observe


class PersistentAgentEngine:
    @staticmethod
    def build_config(
        *,
        organization_id: str,
        user_id: str,
        thread_id: str,
        max_steps: int = 50,
    ) -> dict:
        return {
            "configurable": {
                "thread_id": checkpoint_thread_id(
                    organization_id=organization_id,
                    user_id=user_id,
                    thread_id=thread_id,
                ),
            },
            "recursion_limit": 2 * max_steps + 20,
        }

    @staticmethod
    def validate_identity(
        state: dict,
        organization_id: str,
        user_id: str,
    ) -> None:
        if UUID(state["organization_id"]) != UUID(organization_id) or UUID(
            state["user_id"]
        ) != UUID(user_id):
            raise PermissionError("Checkpoint access denied")

    @staticmethod
    def reset_run_channels() -> dict:
        return {
            "messages": Overwrite([]),
            "visited_agents": Overwrite([]),
            "routing_decisions": Overwrite([]),
            "tool_results": Overwrite([]),
            "execution_steps": Overwrite([]),
            "errors": Overwrite([]),
            "step_count": Overwrite(0),
            "total_prompt_tokens": Overwrite(0),
            "total_completion_tokens": Overwrite(0),
            "total_cost_microusd": Overwrite(0),
            "unknown_cost_calls": Overwrite(0),
            "total_node_latency_ms": Overwrite(0.0),
        }

    @observe("agent.workflow")
    async def execute(
        self,
        request: AgentExecutionRequest,
        *,
        organization_id: str,
        user_id: str,
        thread_id: str | None = None,
    ) -> AgentExecutionResponse:

        organization_id = str(UUID(organization_id))
        user_id = str(UUID(user_id))
        thread_id = str(UUID(thread_id)) if thread_id else str(uuid4())

        await authorize_agent_access(
            organization_id=organization_id,
            user_id=user_id,
        )

        request = request.model_copy(
            update={"objective": guardrail_engine.validate_input(request.objective)}
        )

        config = self.build_config(
            organization_id=organization_id,
            user_id=user_id,
            thread_id=thread_id,
            max_steps=request.max_steps,
        )

        started_at = perf_counter()

        lock_id = config["configurable"]["thread_id"]

        async with (
            acquire_thread_lock(lock_id),
            checkpoint_session() as checkpointer,
        ):
            graph = AgentGraphBuilder().build(
                checkpointer=checkpointer,
            )

            snapshot = await graph.aget_state(config)

            history = []

            if snapshot.values:
                self.validate_identity(
                    snapshot.values,
                    organization_id,
                    user_id,
                )

                if snapshot.next or snapshot.values["status"] not in {
                    "completed",
                    "failed",
                    "cancelled",
                }:
                    raise ValueError("Previous execution is not finished")

                history = build_conversation_history(snapshot.values)

                await graph.aupdate_state(
                    config,
                    self.reset_run_channels(),
                    as_node="finish",
                )

            graph_input = AgentExecutionEngine._build_input(
                request,
                organization_id=organization_id,
                user_id=user_id,
                thread_id=thread_id,
            )

            graph_input["approval_required"] = request.approval_required

            graph_input["conversation_history"] = history

            result = await graph.ainvoke(
                graph_input,
                config=config,
            )

            return AgentExecutionEngine._build_response(
                result,
                (perf_counter() - started_at) * 1000,
            )

    @observe("agent.resume")
    async def resume(
        self,
        *,
        organization_id: str,
        user_id: str,
        thread_id: str,
        decision: ApprovalDecision,
        expected_run_id: str | None = None,
    ) -> AgentExecutionResponse:

        organization_id = str(UUID(organization_id))
        user_id = str(UUID(user_id))
        thread_id = str(UUID(thread_id))

        await authorize_agent_access(
            organization_id=organization_id,
            user_id=user_id,
        )

        config = self.build_config(
            organization_id=organization_id,
            user_id=user_id,
            thread_id=thread_id,
        )

        started_at = perf_counter()

        lock_id = config["configurable"]["thread_id"]

        async with (
            acquire_thread_lock(lock_id),
            checkpoint_session() as checkpointer,
        ):
            graph = AgentGraphBuilder().build(
                checkpointer=checkpointer,
            )

            snapshot = await graph.aget_state(config)

            if not snapshot.values:
                raise ValueError("Thread not found")

            self.validate_identity(
                snapshot.values,
                organization_id,
                user_id,
            )

            if (
                snapshot.values["status"] != "awaiting_approval"
                or "await_approval" not in snapshot.next
            ):
                raise ValueError("Thread is not awaiting approval")

            if (
                expected_run_id is not None
                and snapshot.values["run_id"] != expected_run_id
            ):
                raise ValueError("Approval belongs to a different run")

            result = await graph.ainvoke(
                Command(
                    resume=decision.model_dump(),
                ),
                config=config,
            )

            return AgentExecutionEngine._build_response(
                result,
                (perf_counter() - started_at) * 1000,
            )


persistent_agent_engine = PersistentAgentEngine()
