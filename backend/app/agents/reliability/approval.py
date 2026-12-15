from typing import Literal

from langgraph.types import interrupt
from pydantic import BaseModel, ConfigDict

from app.agents.state import AgentState


class ApprovalDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal["approve", "reject"]


def prepare_approval(state: AgentState) -> dict:
    return {
        "status": "awaiting_approval",
        "requires_approval": True,
        "approval_status": "pending",
        "pending_action": {
            "type": "workflow_execution",
            "run_id": state["run_id"],
            "objective": state["objective"],
        },
    }


def await_approval(state: AgentState) -> dict:
    response = interrupt(
        {
            "type": "workflow_approval",
            "run_id": state["run_id"],
            "thread_id": state["thread_id"],
            "action": state["pending_action"],
            "allowed_decisions": [
                "approve",
                "reject",
            ],
        }
    )

    decision = ApprovalDecision.model_validate(response)

    if decision.decision == "reject":
        return {
            "status": "cancelled",
            "requires_approval": False,
            "approval_status": "rejected",
            "pending_action": None,
            "final_response": ("Workflow execution was rejected."),
        }

    return {
        "status": "running",
        "requires_approval": False,
        "approval_status": "approved",
        "pending_action": None,
    }


def route_approval(
    state: AgentState,
) -> Literal["supervisor", "cancel"]:
    if state["approval_status"] == "approved":
        return "supervisor"

    return "cancel"
