"""Agent Loop — Plan → Execute → Observe → Refine."""
from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from typing import TYPE_CHECKING

import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.executor import Executor
from app.core.planner import Planner, TaskGraph
from app.core.prompt_manager import PromptManager
from app.core.llm_manager import LLMManager
from app.events.bus import EventBus
from app.models.run import Run, RunStatus
from app.models.task_node import TaskNode

if TYPE_CHECKING:
    pass

log = structlog.get_logger(__name__)

MAX_REFINEMENT_CYCLES = 3
MAX_RETRIES_PER_NODE = 3


class AgentLoop:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.planner = Planner()
        self.executor = Executor()
        self.prompt_manager = PromptManager()
        self.llm = LLMManager()
        self.bus = EventBus()

    async def run(self, run_id: str) -> None:
        run = await self._get_run(run_id)
        if not run:
            log.error("Run not found", run_id=run_id)
            return

        tenant_id = run.tenant_id

        try:
            # ── Phase 1: Plan ──────────────────────────────────────────────
            await self._update_run_status(run, RunStatus.PLANNING)
            await self.bus.publish(
                tenant_id=tenant_id, run_id=run_id, event_type="run.started", payload={}
            )

            skills_block = await self._load_skills_block(run)
            memory_block = await self._load_memory_block(run)

            graph = await self.planner.plan(
                user_prompt=run.prompt,
                tenant_id=tenant_id,
                run_id=run_id,
                skills_block=skills_block,
                memory_block=memory_block,
            )

            task_nodes = await self._persist_task_graph(run, graph)

            await self.bus.publish(
                tenant_id=tenant_id,
                run_id=run_id,
                event_type="task.planned",
                payload={"node_count": len(task_nodes), "nodes": [
                    {"id": t.id, "title": t.title, "depends_on": t.depends_on}
                    for t in task_nodes
                ]},
            )

            # ── Phase 2 & 3: Execute + Observe (with refinement) ──────────
            await self._update_run_status(run, RunStatus.EXECUTING)
            refinement_cycle = 0
            failed_observations: list[str] = []

            while refinement_cycle <= MAX_REFINEMENT_CYCLES:
                pending_nodes = [t for t in task_nodes if t.status == "pending"]
                if not pending_nodes:
                    break

                failed = await self._execute_graph(run, task_nodes, tenant_id)

                if not failed:
                    break  # All succeeded

                failed_observations.extend(
                    f"Task '{t.title}': {t.observation}" for t in failed
                )

                if refinement_cycle >= MAX_REFINEMENT_CYCLES:
                    log.warning("Max refinement cycles reached", run_id=run_id)
                    break

                # ── Phase 4: Refine ────────────────────────────────────────
                await self._update_run_status(run, RunStatus.REFINING)
                await self.bus.publish(
                    tenant_id=tenant_id,
                    run_id=run_id,
                    event_type="run.refining",
                    payload={"cycle": refinement_cycle + 1, "failed_count": len(failed)},
                )

                task_nodes = await self._refine(
                    run=run,
                    existing_nodes=task_nodes,
                    failed_observations=failed_observations,
                    graph=graph,
                )
                refinement_cycle += 1

            # ── Summarise and complete ─────────────────────────────────────
            all_failed = [t for t in task_nodes if t.status == "failed"]
            status = RunStatus.FAILED if all_failed and len(all_failed) == len(task_nodes) else RunStatus.COMPLETED

            summary = await self._generate_summary(run, task_nodes)
            run.result_summary = summary
            run.status = status
            run.completed_at = datetime.now(tz=timezone.utc)
            await self.db.commit()

            await self.bus.publish(
                tenant_id=tenant_id,
                run_id=run_id,
                event_type="run.completed" if status == RunStatus.COMPLETED else "run.failed",
                payload={"summary": summary, "status": status},
            )

        except Exception as exc:
            log.error("Agent loop error", run_id=run_id, error=str(exc), exc_info=True)
            run.status = RunStatus.FAILED
            run.error_message = str(exc)
            run.completed_at = datetime.now(tz=timezone.utc)
            await self.db.commit()
            await self.bus.publish(
                tenant_id=tenant_id,
                run_id=run_id,
                event_type="run.failed",
                payload={"error": str(exc)},
            )

    async def _execute_graph(
        self, run: Run, task_nodes: list[TaskNode], tenant_id: str
    ) -> list[TaskNode]:
        """Execute all pending nodes in topological order. Returns failed nodes."""
        node_map = {t.id: t for t in task_nodes}
        failed: list[TaskNode] = []

        # Build execution waves (parallel-safe groups)
        pending = [t for t in task_nodes if t.status == "pending"]
        observations: dict[str, str] = {
            t.id: t.observation for t in task_nodes if t.observation
        }

        while pending:
            # Nodes whose dependencies are all satisfied
            ready = [
                t for t in pending
                if all(
                    node_map[dep].status == "completed"
                    for dep in (t.depends_on or [])
                    if dep in node_map
                )
            ]
            if not ready:
                # Unresolvable dependencies (all remaining depend on failed nodes)
                for t in pending:
                    t.status = "skipped"
                    await self.db.commit()
                break

            # Execute ready nodes in parallel
            results = await asyncio.gather(
                *[self._execute_node(t, run, tenant_id, observations) for t in ready],
                return_exceptions=True,
            )

            for task, result in zip(ready, results):
                pending.remove(task)
                if isinstance(result, Exception):
                    task.status = "failed"
                    task.observation = str(result)
                    failed.append(task)
                elif not result["success"]:
                    task.status = "failed"
                    failed.append(task)
                else:
                    observations[task.id] = result["observation"]

            await self.db.commit()

        return failed

    async def _execute_node(
        self,
        task: TaskNode,
        run: Run,
        tenant_id: str,
        observations: dict[str, str],
    ) -> dict:
        prior_obs = [observations[dep] for dep in (task.depends_on or []) if dep in observations]

        task.status = "running"
        task.started_at = datetime.now(tz=timezone.utc)
        await self.db.commit()

        for attempt in range(MAX_RETRIES_PER_NODE):
            result = await self.executor.execute_node(
                task_id=task.id,
                run_id=run.id,
                tenant_id=tenant_id,
                title=task.title,
                description=task.description or "",
                tool_name=task.tool_name,
                tool_params=task.tool_params,
                prior_observations=prior_obs,
            )

            task.tool_result = result.get("tool_result")
            task.observation = result.get("observation", "")
            task.retry_count = attempt

            if result["success"] or not result.get("needs_retry"):
                break

        task.status = "completed" if result["success"] else "failed"
        task.completed_at = datetime.now(tz=timezone.utc)
        await self.db.commit()
        return result

    async def _refine(
        self,
        run: Run,
        existing_nodes: list[TaskNode],
        failed_observations: list[str],
        graph: TaskGraph,
    ) -> list[TaskNode]:
        import networkx as nx

        graph_json = json.dumps({
            "nodes": [{"id": n.id, "title": n.title, "status": n.status} for n in existing_nodes],
            "edges": [{"from": e.from_, "to": e.to} for e in graph.edges],
        })

        messages = self.prompt_manager.build_refine_prompt(
            original_prompt=run.prompt,
            task_graph_json=graph_json,
            failed_observations=failed_observations,
        )

        raw = await self.llm.complete_json(
            messages=messages,
            tenant_id=run.tenant_id,
            run_id=run.id,
            purpose="refinement",
        )

        new_graph = self.planner._parse_graph(raw)
        self.planner._validate_dag(new_graph)
        self.planner._assign_execution_order(new_graph)

        # Add only new nodes; keep completed ones
        completed_ids = {t.id for t in existing_nodes if t.status == "completed"}
        all_nodes = list(existing_nodes)

        for node_def in new_graph.nodes:
            if node_def.id not in {t.id for t in existing_nodes}:
                new_task = TaskNode(
                    run_id=run.id,
                    tenant_id=run.tenant_id,
                    title=node_def.title,
                    description=node_def.description,
                    tool_name=node_def.tool_name,
                    tool_params=node_def.tool_params,
                    depends_on=[e.from_ for e in new_graph.edges if e.to == node_def.id],
                    execution_order=node_def.execution_order,
                    status="pending",
                )
                self.db.add(new_task)
                all_nodes.append(new_task)
            elif node_def.id not in completed_ids:
                # Reset failed node for retry
                for t in existing_nodes:
                    if t.id == node_def.id and t.status == "failed":
                        t.status = "pending"
                        t.retry_count = 0

        await self.db.commit()
        return all_nodes

    async def _persist_task_graph(self, run: Run, graph: TaskGraph) -> list[TaskNode]:
        nodes = []
        for node_def in graph.nodes:
            task = TaskNode(
                run_id=run.id,
                tenant_id=run.tenant_id,
                title=node_def.title,
                description=node_def.description,
                tool_name=node_def.tool_name,
                tool_params=node_def.tool_params,
                depends_on=graph.get_depends_on(node_def.id),
                execution_order=node_def.execution_order,
                status="pending",
            )
            self.db.add(task)
            nodes.append(task)
        await self.db.commit()
        # Refresh to get DB-assigned IDs
        for task in nodes:
            await self.db.refresh(task)
        return nodes

    async def _generate_summary(self, run: Run, task_nodes: list[TaskNode]) -> str:
        completed = [t for t in task_nodes if t.status == "completed"]
        failed = [t for t in task_nodes if t.status == "failed"]
        observations = " ".join(t.observation or "" for t in completed)[:3000]

        response = await self.llm.complete(
            messages=[
                {"role": "system", "content": "Summarise the agent run result in 2-3 sentences."},
                {"role": "user", "content": (
                    f"Prompt: {run.prompt[:500]}\n"
                    f"Completed tasks: {len(completed)}, Failed: {len(failed)}\n"
                    f"Observations: {observations}"
                )},
            ],
            model=None,
            tenant_id=run.tenant_id,
            run_id=run.id,
            purpose="summary",
        )
        return response

    async def _load_skills_block(self, run: Run) -> str:
        if not run.skill_pack_ids:
            return ""
        from sqlalchemy import select
        from app.models.skill_pack import SkillPack

        result = await self.db.execute(
            select(SkillPack).where(SkillPack.id.in_(run.skill_pack_ids))
        )
        packs = result.scalars().all()
        return "\n\n".join(
            f"### {p.name}\n{p.index_content or ''}" for p in packs
        )

    async def _load_memory_block(self, run: Run) -> str:
        from app.memory.semantic import SemanticMemory
        try:
            mem = SemanticMemory()
            results = await mem.search(
                query=run.prompt[:500],
                tenant_id=run.tenant_id,
                user_id=run.user_id,
                top_k=5,
                db=self.db,
            )
            return "\n".join(f"- {r.content}" for r in results)
        except Exception:
            return ""

    async def _get_run(self, run_id: str) -> Run | None:
        result = await self.db.execute(select(Run).where(Run.id == run_id))
        return result.scalar_one_or_none()

    async def _update_run_status(self, run: Run, status: RunStatus) -> None:
        run.status = status
        if status == RunStatus.EXECUTING:
            run.started_at = datetime.now(tz=timezone.utc)
        await self.db.commit()
