"""Browser tool — uses the agent-infra/sandbox browser SDK service.

The sandbox container ships with a full Chromium instance accessible via:
  AsyncSandbox.browser        — navigation, screenshot, etc.
  AsyncSandbox.browser_page   — page-level operations (get_text, click, fill)
"""
from app.tools.base import BaseTool, ToolResult
from app.core.tool_registry import registry


@registry.register("browser")
class BrowserTool(BaseTool):
    name = "browser"
    description = "Automate a Chromium browser inside the sandbox: navigate, extract text, click, fill forms, screenshot."
    param_schema = {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "enum": ["navigate", "extract_text", "screenshot", "click", "fill"],
            },
            "url": {"type": "string", "description": "URL to navigate to"},
            "selector": {"type": "string", "description": "CSS selector for click/fill"},
            "value": {"type": "string", "description": "Value to type for fill action"},
        },
        "required": ["action"],
    }

    async def execute(self, params: dict, session_id: str) -> ToolResult:
        from app.sandbox.manager import SandboxManager

        tenant_id, run_id = session_id.split(":", 1)
        session = await SandboxManager().get_or_create_session(run_id, tenant_id)

        action = params.get("action", "")

        if action == "navigate":
            result = await session.browser_navigate(params.get("url", ""))
        elif action == "extract_text":
            if params.get("url"):
                await session.browser_navigate(params["url"])
            result = await session.browser_get_text(params.get("selector", "body"))
        else:
            # Fallback: execute as Python via Jupyter kernel using playwright
            url = params.get("url", "")
            selector = params.get("selector", "")
            value = params.get("value", "")
            if action == "click":
                code = (
                    "from playwright.sync_api import sync_playwright\n"
                    "with sync_playwright() as p:\n"
                    "    b = p.chromium.connect_over_cdp('http://localhost:9222')\n"
                    f"    page = b.contexts[0].pages[0]\n"
                    f"    page.click('{selector}')\n"
                    "    print('clicked')\n"
                )
            elif action == "fill":
                code = (
                    "from playwright.sync_api import sync_playwright\n"
                    "with sync_playwright() as p:\n"
                    "    b = p.chromium.connect_over_cdp('http://localhost:9222')\n"
                    f"    page = b.contexts[0].pages[0]\n"
                    f"    page.fill('{selector}', '{value}')\n"
                    "    print('filled')\n"
                )
            else:
                return ToolResult(success=False, error=f"Unknown browser action: {action}")
            result = await session.run_python(code)

        return ToolResult(
            success=result.get("success", False),
            output=result.get("output", ""),
            error=result.get("error"),
        )
