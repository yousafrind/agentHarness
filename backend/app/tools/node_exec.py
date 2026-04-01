from app.tools.base import BaseTool, ToolResult
from app.core.tool_registry import registry


@registry.register("node_exec")
class NodeExecTool(BaseTool):
    name = "node_exec"
    description = "Execute Node.js code in an isolated sandbox and return stdout/stderr."
    param_schema = {
        "type": "object",
        "properties": {
            "code": {"type": "string", "description": "JavaScript code to execute"},
        },
        "required": ["code"],
    }

    async def execute(self, params: dict, session_id: str) -> ToolResult:
        from app.sandbox.manager import SandboxManager

        tenant_id, run_id = session_id.split(":", 1)
        session = await SandboxManager().get_or_create_session(run_id, tenant_id)
        result = await session.run_node(params.get("code", ""))
        return ToolResult(
            success=result.get("success", False),
            output=result.get("output", ""),
            error=result.get("error"),
        )
