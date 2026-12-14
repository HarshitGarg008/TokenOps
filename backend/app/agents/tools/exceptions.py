class ToolError(Exception):
    """Base exception for tool operations."""


class ToolNotFoundError(ToolError):
    """Requested tool is not registered."""


class ToolAlreadyRegisteredError(ToolError):
    """A tool with this name already exists."""


class ToolPermissionError(ToolError):
    """Agent is not permitted to execute this tool."""


class ToolApprovalRequiredError(ToolError):
    """Tool execution requires human approval."""


class ToolValidationError(ToolError):
    """Invalid tool arguments."""


class ToolExecutionError(ToolError):
    """Unexpected tool execution failure."""


class ToolTimeoutError(ToolError):
    """Tool execution exceeded its time limit."""
