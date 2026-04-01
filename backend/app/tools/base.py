"""Base tool ABC and ToolResult schema."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolResult:
    success: bool
    output: Any = None
    error: str | None = None
    artifacts: list[dict] = field(default_factory=list)  # [{filename, path, mime_type}]

    def to_dict(self) -> dict:
        return {
            "success": self.success,
            "output": self.output,
            "error": self.error,
            "artifacts": self.artifacts,
        }


class BaseTool(ABC):
    name: str
    description: str
    param_schema: dict  # JSON Schema for tool_params

    @abstractmethod
    async def execute(self, params: dict, session_id: str) -> ToolResult:
        ...
