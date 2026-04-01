"""Executor — runs a single TaskNode using the tool registry and observes the result."""
from __future__ import annotations

import json
from datetime import datetime, timezone

import structlog

from app.core.llm_manager import LLMManager
from app.core.prompt_manager import PromptManager
from app.core.tool_registry import registry
from app.events.bus import EventBus

log = structlog.get_logger(__name__)


class Executor:
    def __init__(self):
        self.llm = LLMManager()
        self.prompt_manager = PromptManager()
        self.bus = EventBus()

    async def execute_node(
        self,
        *,
        task_id: str,
        run_id: str,
        tenant_id: str,
        title: str,
        description: str,
        tool_name: str | None,
        tool_params: dict | None,
        prior_observations: list[str],
    ) -> dict:
        """
        Execute a single task node. Returns:
        {
            "success": bool,
            "tool_result": dict,
            "observation": str,
            "needs_retry": bool,
        }
        """
        session_id = f"{tenant_id}:{run_id}"

        await self.bus.publish(
            tenant_id=tenant_id,
            run_id=run_id,
            task_id=task_id,
            event_type="task.started",
            payload={"title": title, "tool_name": tool_name},
        )

        # Execute tool (if any)
        tool_result_dict: dict = {"success": True, "output": None, "error": None}
        if tool_name:
            tool = registry.get(tool_name)
            if not tool:
                tool_result_dict = {"success": False, "error": f"Unknown tool: {tool_name}", "output": ""}
            else:
                result = await tool.execute(tool_params or {}, session_id)
                tool_result_dict = result.to_dict()
        else:
            # Pure LLM task — run the description through the LLM
            response = await self.llm.complete(
                messages=[
                    {"role": "system", "content": "Complete the following task and respond concisely."},
                    {"role": "user", "content": description},
                ],
                tenant_id=tenant_id,
                run_id=run_id,
                task_id=task_id,
                purpose="execution",
            )
            tool_result_dict = {"success": True, "output": response, "error": None}

        # Observe the result
        observation_data = await self._observe(
            task_id=task_id,
            run_id=run_id,
            tenant_id=tenant_id,
            title=title,
            description=description,
            tool_name=tool_name or "llm",
            tool_result=json.dumps(tool_result_dict.get("output", ""), default=str)[:4000],
            prior_observations=prior_observations,
        )

        success = observation_data.get("success", False) and tool_result_dict.get("success", False)
        event_type = "task.completed" if success else "task.failed"

        await self.bus.publish(
            tenant_id=tenant_id,
            run_id=run_id,
            task_id=task_id,
            event_type=event_type,
            payload={
                "title": title,
                "observation": observation_data.get("observation", ""),
                "success": success,
            },
        )

        return {
            "success": success,
            "tool_result": tool_result_dict,
            "observation": observation_data.get("observation", ""),
            "needs_retry": observation_data.get("needs_retry", False),
        }

    async def _observe(
        self,
        *,
        task_id: str,
        run_id: str,
        tenant_id: str,
        title: str,
        description: str,
        tool_name: str,
        tool_result: str,
        prior_observations: list[str],
    ) -> dict:
        messages = self.prompt_manager.build_executor_prompt(
            task_title=title,
            task_description=description,
            tool_name=tool_name,
            tool_result=tool_result,
            prior_observations=prior_observations,
        )
        try:
            return await self.llm.complete_json(
                messages=messages,
                model=None,
                tenant_id=tenant_id,
                run_id=run_id,
                task_id=task_id,
                purpose="observation",
            )
        except Exception as exc:
            log.warning("Observation LLM call failed", error=str(exc))
            return {"success": True, "observation": str(tool_result)[:500], "needs_retry": False}
