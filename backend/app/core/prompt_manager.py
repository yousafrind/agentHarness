"""Prompt Manager — assembles structured prompts from Jinja2 templates."""
from __future__ import annotations

from pathlib import Path

import tiktoken
from jinja2 import Environment, FileSystemLoader, select_autoescape

# Templates live next to this file in a prompts/ subdirectory
TEMPLATES_DIR = Path(__file__).parent.parent / "prompts"
TEMPLATES_DIR.mkdir(exist_ok=True)

_env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    autoescape=select_autoescape([]),
    trim_blocks=True,
    lstrip_blocks=True,
)

# ~100k token budget guard; use cl100k_base as a safe approximation for Claude
_enc = tiktoken.get_encoding("cl100k_base")
MAX_TOKENS = 80_000


def _count_tokens(text: str) -> int:
    return len(_enc.encode(text))


def _truncate_to_budget(text: str, budget: int) -> str:
    tokens = _enc.encode(text)
    if len(tokens) <= budget:
        return text
    return _enc.decode(tokens[:budget]) + "\n[...truncated...]"


class PromptManager:
    def build_planner_prompt(
        self,
        *,
        user_prompt: str,
        skills_block: str = "",
        memory_block: str = "",
        context_block: str = "",
    ) -> list[dict]:
        system = self._render(
            "planner_system.j2",
            skills_block=skills_block,
            memory_block=memory_block,
            context_block=context_block,
        )
        return [
            {"role": "system", "content": system},
            {"role": "user", "content": user_prompt},
        ]

    def build_executor_prompt(
        self,
        *,
        task_title: str,
        task_description: str,
        tool_name: str,
        tool_result: str,
        prior_observations: list[str],
    ) -> list[dict]:
        system = self._render(
            "executor_system.j2",
            task_title=task_title,
            task_description=task_description,
            prior_observations=prior_observations,
        )
        return [
            {"role": "system", "content": system},
            {"role": "user", "content": f"Tool: {tool_name}\nResult:\n{tool_result}"},
        ]

    def build_refine_prompt(
        self,
        *,
        original_prompt: str,
        task_graph_json: str,
        failed_observations: list[str],
    ) -> list[dict]:
        system = self._render(
            "refine_system.j2",
            original_prompt=original_prompt,
            task_graph_json=task_graph_json,
            failed_observations=failed_observations,
        )
        return [
            {"role": "system", "content": system},
            {"role": "user", "content": "Revise the task graph to address the failures above."},
        ]

    def _render(self, template_name: str, **kwargs) -> str:
        try:
            tmpl = _env.get_template(template_name)
        except Exception:
            # Fallback inline template if file missing
            return self._fallback(template_name, **kwargs)

        rendered = tmpl.render(**kwargs)
        # Enforce token budget
        total = _count_tokens(rendered)
        if total > MAX_TOKENS:
            # Trim memory_block first, then context_block
            if "memory_block" in kwargs and kwargs["memory_block"]:
                kwargs["memory_block"] = _truncate_to_budget(kwargs["memory_block"], MAX_TOKENS // 4)
                rendered = tmpl.render(**kwargs)
        return rendered

    def _fallback(self, template_name: str, **kwargs) -> str:
        """Inline fallbacks so the system works before template files exist."""
        if "planner" in template_name:
            parts = [
                "You are an expert AI planner. Decompose the user's request into a JSON task graph.",
                "Output ONLY valid JSON with schema: {\"nodes\": [...], \"edges\": [...]}",
            ]
            if kwargs.get("skills_block"):
                parts.append(f"\n## Available Skills\n{kwargs['skills_block']}")
            if kwargs.get("memory_block"):
                parts.append(f"\n## Relevant Memory\n{kwargs['memory_block']}")
            return "\n".join(parts)
        if "executor" in template_name:
            return (
                f"You are an AI executor. Task: {kwargs.get('task_title', '')}.\n"
                "Analyse the tool result and provide a concise observation."
            )
        if "refine" in template_name:
            return (
                "You are an AI planner. Revise the task graph to address failures. "
                "Output ONLY valid JSON."
            )
        return "You are a helpful AI assistant."
