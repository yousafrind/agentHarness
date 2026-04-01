import asyncio

from celery import shared_task

from app.queue.manager import app


@app.task(
    name="app.queue.tasks.run_agent_loop",
    bind=True,
    max_retries=3,
    default_retry_delay=10,
    autoretry_for=(Exception,),
)
def run_agent_loop(self, run_id: str) -> dict:
    """Execute the agent loop for a run. Runs async code inside Celery sync task."""
    from app.core.orchestrator import Orchestrator

    async def _run():
        orchestrator = Orchestrator()
        await orchestrator.execute_run(run_id)

    asyncio.run(_run())
    return {"run_id": run_id, "status": "completed"}


@app.task(
    name="app.queue.tasks.generate_skill_pack",
    bind=True,
    max_retries=2,
    default_retry_delay=30,
    autoretry_for=(Exception,),
)
def generate_skill_pack(self, skill_pack_id: str) -> dict:
    from app.core.skill_manager import SkillManager

    async def _run():
        manager = SkillManager()
        await manager.generate(skill_pack_id)

    asyncio.run(_run())
    return {"skill_pack_id": skill_pack_id}


@app.task(name="app.queue.tasks.cleanup_sandbox")
def cleanup_sandbox() -> None:
    from app.sandbox.manager import SandboxManager

    async def _run():
        manager = SandboxManager()
        await manager.cleanup_expired()

    asyncio.run(_run())


@app.task(name="app.queue.tasks.process_artifact")
def process_artifact(artifact_id: str) -> None:
    pass  # Reserved for post-processing (thumbnail gen, PDF indexing, etc.)
