"""Tool Registry — singleton mapping tool_name → BaseTool instance."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.tools.base import BaseTool


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, "BaseTool"] = {}

    def register(self, name: str):
        """Decorator: @registry.register('python_exec')"""
        def decorator(cls):
            instance = cls()
            self._tools[name] = instance
            return cls
        return decorator

    def get(self, name: str) -> "BaseTool | None":
        return self._tools.get(name)

    def list_tools(self) -> list[dict]:
        return [
            {
                "name": t.name,
                "description": t.description,
                "param_schema": t.param_schema,
            }
            for t in self._tools.values()
        ]


# Singleton
registry = ToolRegistry()

# Register all tools by importing them
def _load_tools():
    from app.tools import python_exec, node_exec, shell_exec, filesystem, external_api, browser  # noqa: F401

_load_tools()
