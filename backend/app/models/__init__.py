# Import all models here so SQLAlchemy metadata is populated before create_all
from app.models.tenant import Tenant  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.run import Run  # noqa: F401
from app.models.task_node import TaskNode  # noqa: F401
from app.models.artifact import Artifact  # noqa: F401
from app.models.skill_pack import SkillPack  # noqa: F401
from app.models.memory_entry import MemoryEntry, MemoryEmbedding  # noqa: F401
from app.models.llm_usage import LLMUsage  # noqa: F401
from app.models.event_log import EventLog  # noqa: F401

all_models = [
    Tenant, User, Run, TaskNode, Artifact, SkillPack,
    MemoryEntry, MemoryEmbedding, LLMUsage, EventLog,
]
