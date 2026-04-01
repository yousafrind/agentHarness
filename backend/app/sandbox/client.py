"""Sandbox client — wraps the agent-infra/sandbox SDK (https://github.com/agent-infra/sandbox).

Uses the official `agent-sandbox` Python SDK:
  pip install agent-sandbox

SDK classes: AsyncSandbox (async) with services:
  .jupyter  — Python code execution (stateful kernel)
  .bash     — Shell/bash command execution (stateful session)
  .nodejs   — Node.js code execution (stateful session)
  .file     — File read/write/list/glob/grep
"""
from __future__ import annotations

import structlog

log = structlog.get_logger(__name__)


class SandboxSession:
    """
    Wraps an AsyncSandbox instance together with its per-language session IDs.
    One SandboxSession is created per agent run; sessions persist for the run lifetime.
    """

    def __init__(self, base_url: str):
        from agent_sandbox import AsyncSandbox  # type: ignore[import]

        self._sdk = AsyncSandbox(base_url=base_url, timeout=120.0)
        self._jupyter_session_id: str | None = None
        self._bash_session_id: str | None = None
        self._node_session_id: str | None = None

    # ── Python (Jupyter kernel) ────────────────────────────────────────────

    async def run_python(self, code: str) -> dict:
        try:
            if not self._jupyter_session_id:
                resp = await self._sdk.jupyter.create_session(kernel_name="python3")
                self._jupyter_session_id = resp.data.session_id

            result = await self._sdk.jupyter.execute_code(
                code=code,
                kernel_name="python3",
                session_id=self._jupyter_session_id,
            )
            output = _extract_output(result)
            return {"success": True, "output": output, "error": None}
        except Exception as exc:
            log.error("Python exec failed", error=str(exc))
            return {"success": False, "output": "", "error": str(exc)}

    # ── Shell / Bash ───────────────────────────────────────────────────────

    async def run_shell(self, command: str) -> dict:
        try:
            if not self._bash_session_id:
                resp = await self._sdk.bash.create_session()
                self._bash_session_id = resp.data.session_id

            result = await self._sdk.bash.exec_command(
                command=command,
                session_id=self._bash_session_id,
            )
            output = _extract_output(result)
            return {"success": True, "output": output, "error": None}
        except Exception as exc:
            log.error("Shell exec failed", error=str(exc))
            return {"success": False, "output": "", "error": str(exc)}

    # ── Node.js ────────────────────────────────────────────────────────────

    async def run_node(self, code: str) -> dict:
        try:
            if not self._node_session_id:
                resp = await self._sdk.nodejs.create_session()
                self._node_session_id = resp.data.session_id

            result = await self._sdk.nodejs.execute_code(
                code=code,
                session_id=self._node_session_id,
            )
            output = _extract_output(result)
            return {"success": True, "output": output, "error": None}
        except Exception as exc:
            log.error("Node exec failed", error=str(exc))
            return {"success": False, "output": "", "error": str(exc)}

    # ── File operations ────────────────────────────────────────────────────

    async def read_file(self, path: str) -> dict:
        try:
            result = await self._sdk.file.read_file(path=path)
            return {"success": True, "content": result.data.content, "error": None}
        except Exception as exc:
            return {"success": False, "content": "", "error": str(exc)}

    async def write_file(self, path: str, content: str) -> dict:
        try:
            await self._sdk.file.write_file(path=path, content=content)
            return {"success": True, "output": f"Written to {path}", "error": None}
        except Exception as exc:
            return {"success": False, "output": "", "error": str(exc)}

    async def list_files(self, path: str = "/home") -> dict:
        try:
            result = await self._sdk.file.list_path(path=path)
            entries = [e.name if hasattr(e, "name") else str(e) for e in (result.data.entries or [])]
            return {"success": True, "files": entries, "error": None}
        except Exception as exc:
            return {"success": False, "files": [], "error": str(exc)}

    async def glob(self, pattern: str) -> dict:
        try:
            result = await self._sdk.file.glob(pattern=pattern)
            return {"success": True, "paths": result.data.paths or [], "error": None}
        except Exception as exc:
            return {"success": False, "paths": [], "error": str(exc)}

    async def grep(self, pattern: str, path: str) -> dict:
        try:
            result = await self._sdk.file.grep(pattern=pattern, path=path)
            return {"success": True, "matches": result.data.matches or [], "error": None}
        except Exception as exc:
            return {"success": False, "matches": [], "error": str(exc)}

    # ── Browser ────────────────────────────────────────────────────────────

    async def browser_navigate(self, url: str) -> dict:
        try:
            result = await self._sdk.browser.navigate(url=url)
            return {"success": True, "output": str(result), "error": None}
        except Exception as exc:
            return {"success": False, "output": "", "error": str(exc)}

    async def browser_get_text(self, selector: str = "body") -> dict:
        try:
            result = await self._sdk.browser_page.get_text(selector=selector)
            output = result.data.text if hasattr(result, "data") else str(result)
            return {"success": True, "output": output[:8000], "error": None}
        except Exception as exc:
            return {"success": False, "output": "", "error": str(exc)}

    async def close(self) -> None:
        try:
            await self._sdk.__aclose__()
        except Exception:
            pass


def _extract_output(result) -> str:
    """Pull text output from an SDK response regardless of its shape."""
    if result is None:
        return ""
    if hasattr(result, "data"):
        data = result.data
        # Jupyter returns outputs list
        if hasattr(data, "outputs") and data.outputs:
            parts = []
            for o in data.outputs:
                text = getattr(o, "text", None) or getattr(o, "data", {})
                if isinstance(text, dict):
                    text = text.get("text/plain", "")
                parts.append(str(text))
            return "\n".join(parts)
        # Bash / Node return output field
        for attr in ("output", "stdout", "result", "content"):
            val = getattr(data, attr, None)
            if val is not None:
                return str(val)
    return str(result)
