"""Planner — converts a user prompt into a validated TaskGraph DAG."""
from __future__ import annotations

import json
from graphlib import CycleError, TopologicalSorter
from uuid import uuid4

import structlog
from pydantic import BaseModel

from app.core.llm_manager import LLMManager
from app.core.prompt_manager import PromptManager

log = structlog.get_logger(__name__)


class TaskNodeDef(BaseModel):
    id: str
    title: str
    description: str = ""
    tool_name: str | None = None
    tool_params: dict | None = None
    execution_order: int = 0


class TaskEdge(BaseModel):
    from_: str
    to: str

    model_config = {"populate_by_name": True}


class TaskGraph(BaseModel):
    nodes: list[TaskNodeDef]
    edges: list[TaskEdge]

    def get_depends_on(self, node_id: str) -> list[str]:
        return [e.from_ for e in self.edges if e.to == node_id]

    def topological_order(self) -> list[str]:
        graph: dict[str, set] = {n.id: set() for n in self.nodes}
        for edge in self.edges:
            graph[edge.to].add(edge.from_)
        ts = TopologicalSorter(graph)
        return list(ts.static_order())


class Planner:
    def __init__(self):
        self.llm = LLMManager()
        self.prompt_manager = PromptManager()

    async def plan(
        self,
        *,
        user_prompt: str,
        tenant_id: str,
        run_id: str,
        skills_block: str = "",
        memory_block: str = "",
    ) -> TaskGraph:
        messages = self.prompt_manager.build_planner_prompt(
            user_prompt=user_prompt,
            skills_block=skills_block,
            memory_block=memory_block,
        )

        raw = await self.llm.complete_json(
            messages=messages,
            model=None,  # uses default_model
            tenant_id=tenant_id,
            run_id=run_id,
            purpose="planning",
        )

        graph = self._parse_graph(raw)
        self._validate_dag(graph)
        self._assign_execution_order(graph)

        log.info(
            "Plan created",
            run_id=run_id,
            node_count=len(graph.nodes),
            edge_count=len(graph.edges),
        )
        return graph

    def _parse_graph(self, raw: dict) -> TaskGraph:
        nodes = []
        for n in raw.get("nodes", []):
            nodes.append(
                TaskNodeDef(
                    id=n.get("id", str(uuid4())),
                    title=n.get("title", "Unnamed task"),
                    description=n.get("description", ""),
                    tool_name=n.get("tool_name"),
                    tool_params=n.get("tool_params"),
                    execution_order=n.get("execution_order", 0),
                )
            )

        edges = []
        for e in raw.get("edges", []):
            edges.append(
                TaskEdge(
                    from_=e.get("from", e.get("from_", "")),
                    to=e.get("to", ""),
                )
            )

        return TaskGraph(nodes=nodes, edges=edges)

    def _validate_dag(self, graph: TaskGraph) -> None:
        node_ids = {n.id for n in graph.nodes}

        # Check edge references
        for edge in graph.edges:
            if edge.from_ not in node_ids:
                raise ValueError(f"Edge references unknown node: {edge.from_}")
            if edge.to not in node_ids:
                raise ValueError(f"Edge references unknown node: {edge.to}")

        # Cycle detection via topological sort
        try:
            graph.topological_order()
        except CycleError as e:
            raise ValueError(f"Task graph contains a cycle: {e}") from e

    def _assign_execution_order(self, graph: TaskGraph) -> None:
        ordered = graph.topological_order()
        order_map = {node_id: idx for idx, node_id in enumerate(ordered)}
        for node in graph.nodes:
            node.execution_order = order_map.get(node.id, 0)
