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

        assert len(tools) == 1
        assert tools[0].name == "estimate_token_cost"

    def test_general_agent_tools(self, registry):
        register_default_tools(registry)

        tools = registry.get_tools_for_agent("general_agent")

        assert len(tools) == 1
        assert tools[0].name == "health_check"

    def test_agent_without_tools(self, registry):
        register_default_tools(registry)

        assert registry.get_tools_for_agent("rag_agent") == []

    def test_tool_definitions(self, registry):
        register_default_tools(registry)

        definitions = registry.get_tool_definitions("cost_agent")

        assert len(definitions) == 1

        definition = definitions[0]

        assert definition["name"] == "estimate_token_cost"
        assert "description" in definition
        assert "parameters" in definition

    def test_default_registration_is_idempotent(self, registry):
        register_default_tools(registry)
        register_default_tools(registry)

        assert registry.count == 2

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
