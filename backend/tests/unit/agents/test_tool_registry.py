import pytest

from app.agents.tools import register_default_tools
from app.agents.tools.diagnostic_tools import (
    CostEstimateTool,
    HealthCheckTool,
)
from app.agents.tools.exceptions import (
    ToolAlreadyRegisteredError,
    ToolNotFoundError,
)
from app.agents.tools.registry import ToolRegistry

EXPECTED_DEFAULT_TOOLS = {
    "health_check",
    "estimate_token_cost",
    "get_usage_summary",
    "get_cost_by_model",
    "get_cost_by_provider",
    "get_daily_usage",
    "get_latency",
    "get_token_distribution",
    "get_budget_status",
    "query_knowledge",
}

EXPECTED_COST_TOOLS = {
    "estimate_token_cost",
    "get_usage_summary",
    "get_cost_by_model",
    "get_cost_by_provider",
    "get_daily_usage",
    "get_token_distribution",
    "get_budget_status",
}


@pytest.fixture
def registry():
    return ToolRegistry()


class TestToolRegistry:
    def test_register_tool(self, registry):
        registry.register(HealthCheckTool())

        assert registry.count == 1
        assert registry.exists("health_check")

    def test_get_tool(self, registry):
        registry.register(HealthCheckTool())

        tool = registry.get("health_check")

        assert isinstance(tool, HealthCheckTool)

    def test_duplicate_registration(self, registry):
        registry.register(HealthCheckTool())

        with pytest.raises(ToolAlreadyRegisteredError):
            registry.register(HealthCheckTool())

    def test_missing_tool(self, registry):
        with pytest.raises(ToolNotFoundError):
            registry.get("unknown_tool")

    def test_unregister_tool(self, registry):
        registry.register(HealthCheckTool())
        registry.unregister("health_check")

        assert registry.count == 0
        assert not registry.exists("health_check")

    def test_unregister_missing_tool(self, registry):
        with pytest.raises(ToolNotFoundError):
            registry.unregister("unknown_tool")

    def test_list_tools(self, registry):
        registry.register(HealthCheckTool())
        registry.register(CostEstimateTool())

        assert len(registry.list_tools()) == 2

    def test_agent_specific_tools(self, registry):
        register_default_tools(registry)

        tools = registry.get_tools_for_agent("cost_agent")

        assert {tool.name for tool in tools} == EXPECTED_COST_TOOLS

    def test_general_agent_tools(self, registry):
        register_default_tools(registry)

        tools = registry.get_tools_for_agent("general_agent")

        assert len(tools) == 1
        assert tools[0].name == "health_check"

    def test_rag_agent_tools(self, registry):
        register_default_tools(registry)

        tools = registry.get_tools_for_agent("rag_agent")

        assert {tool.name for tool in tools} == {"query_knowledge"}

    def test_finish_agent_has_no_tools(self, registry):
        register_default_tools(registry)

        assert registry.get_tools_for_agent("finish") == []

    def test_tool_definitions(self, registry):
        register_default_tools(registry)

        definitions = registry.get_tool_definitions("cost_agent")

        assert {definition["name"] for definition in definitions} == EXPECTED_COST_TOOLS

        for definition in definitions:
            assert definition["description"]
            assert isinstance(definition["parameters"], dict)
            assert definition["parameters"]["type"] == "object"
            assert definition["requires_approval"] is False

    def test_default_registration_is_idempotent(self, registry):
        register_default_tools(registry)

        original_tools = {tool.name: tool for tool in registry.list_tools()}

        register_default_tools(registry)

        assert registry.count == 10

        assert {tool.name for tool in registry.list_tools()} == EXPECTED_DEFAULT_TOOLS

        for name, tool in original_tools.items():
            assert registry.get(name) is tool

    def test_registry_isolation(self):
        first = ToolRegistry()
        second = ToolRegistry()

        first.register(HealthCheckTool())

        assert first.count == 1
        assert second.count == 0

    def test_invalid_tool_name(self, registry):
        class InvalidTool(HealthCheckTool):
            name = "invalid tool name"

        with pytest.raises(ValueError):
            registry.register(InvalidTool())

    def test_invalid_timeout(self, registry):
        class InvalidTool(HealthCheckTool):
            timeout_seconds = -1.0

        with pytest.raises(ValueError):
            registry.register(InvalidTool())
