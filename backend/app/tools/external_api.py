import httpx

from app.tools.base import BaseTool, ToolResult
from app.core.tool_registry import registry


@registry.register("external_api")
class ExternalAPITool(BaseTool):
    name = "external_api"
    description = "Make an HTTP request to an external API."
    param_schema = {
        "type": "object",
        "properties": {
            "method": {"type": "string", "enum": ["GET", "POST", "PUT", "PATCH", "DELETE"], "default": "GET"},
            "url": {"type": "string"},
            "headers": {"type": "object"},
            "body": {"type": "object"},
            "params": {"type": "object"},
        },
        "required": ["url"],
    }

    async def execute(self, params: dict, session_id: str) -> ToolResult:
        method = params.get("method", "GET").upper()
        url = params.get("url", "")
        headers = params.get("headers", {})
        body = params.get("body")
        query_params = params.get("params")

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.request(
                    method=method,
                    url=url,
                    headers=headers,
                    json=body,
                    params=query_params,
                )
            return ToolResult(
                success=resp.status_code < 400,
                output={"status_code": resp.status_code, "body": resp.text[:10000]},
                error=None if resp.status_code < 400 else f"HTTP {resp.status_code}",
            )
        except Exception as e:
            return ToolResult(success=False, error=str(e))
