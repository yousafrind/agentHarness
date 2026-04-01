from app.tools.base import BaseTool, ToolResult
from app.core.tool_registry import registry


@registry.register("python_exec")
class PythonExecTool(BaseTool):
    name = "python_exec"
    description = "Execute Python code in an isolated sandbox and return stdout/stderr."
    param_schema = {
        "type": "object",
        "properties": {
            "code": {"type": "string", "description": "Python code to execute"},
        },
        "required": ["code"],
    }

    async def execute(self, params: dict, session_id: str) -> ToolResult:
        from app.sandbox.manager import SandboxManager

        tenant_id, run_id = session_id.split(":", 1)
        session = await SandboxManager().get_or_create_session(run_id, tenant_id)
        result = await session.run_python(params.get("code", ""))
        return ToolResult(
            success=result.get("success", False),
            output=result.get("output", ""),
            error=result.get("error"),
        )
