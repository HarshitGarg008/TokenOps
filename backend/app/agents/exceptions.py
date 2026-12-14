class AgentExecutionError(Exception):
    """Base exception for agent execution."""


class AgentExecutionLimitError(AgentExecutionError):
    """Graph execution limit exceeded."""


class AgentWorkflowError(AgentExecutionError):
    """Unexpected workflow execution failure."""
