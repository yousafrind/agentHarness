from celery import Celery

from app.config import get_settings

settings = get_settings()

app = Celery(
    "agentruntime",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.queue.tasks"],
)

app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_routes={
        "app.queue.tasks.run_agent_loop": {"queue": "high"},
        "app.queue.tasks.generate_skill_pack": {"queue": "low"},
        "app.queue.tasks.cleanup_sandbox": {"queue": "default"},
        "app.queue.tasks.process_artifact": {"queue": "default"},
    },
    beat_schedule={
        "cleanup-expired-sandboxes": {
            "task": "app.queue.tasks.cleanup_sandbox",
            "schedule": 300.0,  # every 5 minutes
        },
    },
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
)
