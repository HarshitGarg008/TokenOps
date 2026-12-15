from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph

from app.agents.initializer import AgentInitializer
from app.agents.nodes.anomaly_agent import AnomalyAgent
from app.agents.nodes.budget_agent import BudgetAgent
from app.agents.nodes.cost_agent import CostAgent
from app.agents.nodes.general_agent import GeneralAgent
from app.agents.nodes.optimization_agent import OptimizationAgent
from app.agents.nodes.rag_agent import RAGAgent
from app.agents.nodes.routing_agent import RoutingAgent
from app.agents.orchestration import ResponseSynthesizer
from app.agents.reliability.approval import (
    await_approval,
    prepare_approval,
    route_approval,
)
from app.agents.schemas import AgentInput
from app.agents.state import AgentName, AgentState
from app.agents.supervisor import Supervisor
from app.agents.tools import register_default_tools


class AgentGraphBuilder:
    def __init__(self):
        register_default_tools()

        self.initializer = AgentInitializer()
        self.supervisor = Supervisor()
        self.synthesizer = ResponseSynthesizer()

        self.agents = {
            "cost_agent": CostAgent(),
            "budget_agent": BudgetAgent(),
            "routing_agent": RoutingAgent(),
            "anomaly_agent": AnomalyAgent(),
            "rag_agent": RAGAgent(),
            "optimization_agent": OptimizationAgent(),
            "general_agent": GeneralAgent(),
        }

    def route_next_agent(
        self,
        state: AgentState,
    ) -> AgentName:

        if state["step_count"] >= state["max_steps"]:
            return "finish"

        next_agent = state["next_agent"]

        if next_agent in self.agents and next_agent not in state["visited_agents"]:
            return next_agent

        return "finish"

    async def finalize(
        self,
        state: AgentState,
    ) -> dict:

        return await self.synthesizer.finalize(state)

    def build(
        self,
        checkpointer: BaseCheckpointSaver | None = None,
    ):

        graph = StateGraph(
            AgentState,
            input_schema=AgentInput,
        )

        # ==========================================
        # REGISTER CORE NODES
        # ==========================================

        graph.add_node(
            "initialize",
            self.initializer.execute,
        )

        graph.add_node(
            "prepare_approval",
            prepare_approval,
        )

        graph.add_node(
            "await_approval",
            await_approval,
        )

        graph.add_node(
            "supervisor",
            self.supervisor.aexecute,
        )

        # ==========================================
        # REGISTER SPECIALIZED AGENTS
        # ==========================================

        for agent_name, agent in self.agents.items():
            graph.add_node(
                agent_name,
                agent.aexecute,
            )

        graph.add_node(
            "finish",
            self.finalize,
        )

        # ==========================================
        # INITIALIZATION
        # ==========================================

        graph.add_edge(
            START,
            "initialize",
        )

        # ==========================================
        # HUMAN-IN-THE-LOOP APPROVAL
        # ==========================================

        graph.add_conditional_edges(
            "initialize",
            lambda state: (
                "prepare_approval"
                if state.get("approval_required", False)
                else "supervisor"
            ),
            {
                "prepare_approval": "prepare_approval",
                "supervisor": "supervisor",
            },
        )

        graph.add_edge(
            "prepare_approval",
            "await_approval",
        )

        graph.add_conditional_edges(
            "await_approval",
            route_approval,
            {
                "supervisor": "supervisor",
                "cancel": END,
            },
        )

        # ==========================================
        # SUPERVISOR ROUTING
        # ==========================================

        graph.add_conditional_edges(
            "supervisor",
            self.route_next_agent,
            {
                "cost_agent": "cost_agent",
                "budget_agent": "budget_agent",
                "routing_agent": "routing_agent",
                "anomaly_agent": "anomaly_agent",
                "rag_agent": "rag_agent",
                "optimization_agent": "optimization_agent",
                "general_agent": "general_agent",
                "finish": "finish",
            },
        )

        # ==========================================
        # AGENT FEEDBACK LOOP
        # ==========================================

        for agent_name in self.agents:
            graph.add_edge(
                agent_name,
                "supervisor",
            )

        # ==========================================
        # FINAL RESPONSE
        # ==========================================

        graph.add_edge(
            "finish",
            END,
        )

        return graph.compile(
            checkpointer=checkpointer,
        )
