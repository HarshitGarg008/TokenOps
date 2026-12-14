from langchain_core.messages import AIMessage
from langgraph.graph import END, START, StateGraph

from app.agents.initializer import AgentInitializer
from app.agents.nodes.placeholder_agent import PlaceholderAgent
from app.agents.schemas import AgentInput
from app.agents.state import AgentName, AgentState
from app.agents.supervisor import Supervisor


class AgentGraphBuilder:
    def __init__(self):
        self.initializer = AgentInitializer()
        self.supervisor = Supervisor()

        self.agents = {
            "cost_agent": PlaceholderAgent(
                "cost_agent",
                "Analyze LLM expenditure",
            ),
            "budget_agent": PlaceholderAgent(
                "budget_agent",
                "Analyze organizational budgets",
            ),
            "routing_agent": PlaceholderAgent(
                "routing_agent",
                "Analyze model routing",
            ),
            "anomaly_agent": PlaceholderAgent(
                "anomaly_agent",
                "Detect unusual usage patterns",
            ),
            "rag_agent": PlaceholderAgent(
                "rag_agent",
                "Retrieve organizational knowledge",
            ),
            "optimization_agent": PlaceholderAgent(
                "optimization_agent",
                "Recommend cost optimizations",
            ),
            "general_agent": PlaceholderAgent(
                "general_agent",
                "Handle general objectives",
            ),
        }

    def route_next_agent(
        self,
        state: AgentState,
    ) -> AgentName:
        if state["step_count"] >= state["max_steps"]:
            return "finish"

        next_agent = state["next_agent"]

        if next_agent in self.agents:
            return next_agent

        return "finish"

    def finalize(self, state: AgentState) -> dict:
        agent_responses = [
            message.content
            for message in state["messages"]
            if isinstance(message, AIMessage) and isinstance(message.content, str)
        ]

        final_response = "\n\n".join(agent_responses)

        limit_reached = state["step_count"] >= state["max_steps"]

        if limit_reached:
            final_response += (
                "\n\nExecution step limit reached. Results may be incomplete."
            )

        final_response = final_response.strip() or "No agent response was generated."

        return {
            "current_agent": "finish",
            "next_agent": "finish",
            "status": "completed",
            "final_response": final_response,
            "messages": [
                AIMessage(
                    content=final_response,
                    name="finish",
                )
            ],
        }

    def build(self):
        graph = StateGraph(
            AgentState,
            input_schema=AgentInput,
        )

        graph.add_node(
            "initialize",
            self.initializer.execute,
        )

        graph.add_node(
            "supervisor",
            self.supervisor.execute,
        )

        for agent_name, agent in self.agents.items():
            graph.add_node(
                agent_name,
                agent.execute,
            )

        graph.add_node(
            "finish",
            self.finalize,
        )

        graph.add_edge(START, "initialize")

        graph.add_edge(
            "initialize",
            "supervisor",
        )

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

        for agent_name in self.agents:
            graph.add_edge(
                agent_name,
                "supervisor",
            )

        graph.add_edge("finish", END)

        return graph.compile()
