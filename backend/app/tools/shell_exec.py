from app.tools.base import BaseTool, ToolResult
from app.core.tool_registry import registry


@registry.register("shell_exec")
class ShellExecTool(BaseTool):
    name = "shell_exec"
    description = "Execute a shell command in an isolated sandbox."
    param_schema = {
        "type": "object",
        "properties": {
            "command": {"type": "string", "description": "Shell command to execute"},
        },
        "required": ["command"],
    }

    async def execute(self, params: dict, session_id: str) -> ToolResult:
        from app.sandbox.manager import SandboxManager

        tenant_id, run_id = session_id.split(":", 1)
        session = await SandboxManager().get_or_create_session(run_id, tenant_id)
        result = await session.run_shell(params.get("command", ""))
        return ToolResult(
            success=result.get("success", False),
            output=result.get("output", ""),
            error=result.get("error"),
        )
