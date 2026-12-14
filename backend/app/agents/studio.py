from app.agents.graph_builder import AgentGraphBuilder
from app.agents.tools import register_default_tools

register_default_tools()

graph = AgentGraphBuilder().build()
