from app.tools.base import BaseTool, ToolResult
from app.core.tool_registry import registry


@registry.register("filesystem")
class FilesystemTool(BaseTool):
    name = "filesystem"
    description = "Read, write, or list files in the sandbox workspace."
    param_schema = {
        "type": "object",
        "properties": {
            "operation": {"type": "string", "enum": ["read", "write", "list", "glob", "grep"]},
            "path": {"type": "string"},
            "content": {"type": "string", "description": "Required for write operation"},
            "pattern": {"type": "string", "description": "Glob pattern or regex for glob/grep operations"},
        },
        "required": ["operation", "path"],
    }

    async def execute(self, params: dict, session_id: str) -> ToolResult:
        from app.sandbox.manager import SandboxManager

        tenant_id, run_id = session_id.split(":", 1)
        session = await SandboxManager().get_or_create_session(run_id, tenant_id)

        op = params.get("operation", "read")
        path = params.get("path", "/home")

        if op == "read":
            result = await session.read_file(path)
            return ToolResult(
                success=result.get("success", False),
                output=result.get("content", ""),
                error=result.get("error"),
            )
        elif op == "write":
            result = await session.write_file(path, params.get("content", ""))
        elif op == "list":
            result = await session.list_files(path)
            return ToolResult(
                success=result.get("success", False),
                output="\n".join(result.get("files", [])),
                error=result.get("error"),
            )
        elif op == "glob":
            result = await session.glob(params.get("pattern", path))
            return ToolResult(
                success=result.get("success", False),
                output="\n".join(result.get("paths", [])),
                error=result.get("error"),
            )
        elif op == "grep":
            result = await session.grep(
                pattern=params.get("pattern", ""),
                path=path,
            )
            return ToolResult(
                success=result.get("success", False),
                output="\n".join(str(m) for m in result.get("matches", [])),
                error=result.get("error"),
            )
        else:
            return ToolResult(success=False, error=f"Unknown operation: {op}")

        return ToolResult(
            success=result.get("success", False),
            output=result.get("output", ""),
            error=result.get("error"),
        )
