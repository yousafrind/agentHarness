"""Skill Manager — generates domain skill packs using the LLM."""
from __future__ import annotations

import structlog
from sqlalchemy import select

from app.core.llm_manager import LLMManager
from app.db.session import async_session_factory
from app.db.supabase import get_supabase_client
from app.models.skill_pack import SkillPack

log = structlog.get_logger(__name__)

PACK_FILES = ["rules.md", "examples.md", "tools.md", "algorithms.md", "derivations.md"]

GENERATION_PROMPT = """You are an expert knowledge engineer creating a skill pack for an AI agent system.

Generate comprehensive content for the {domain} domain skill pack named "{name}".

For the file "{filename}", produce detailed, actionable content that an AI agent can use to reason about and solve problems in this domain.

Guidelines by file:
- rules.md: Domain constraints, best practices, and invariants the agent must follow
- examples.md: Concrete worked examples with inputs, steps, and outputs
- tools.md: List of tools, libraries, APIs relevant to this domain with usage patterns
- algorithms.md: Key algorithms and numerical methods with pseudocode
- derivations.md: Mathematical or logical derivations needed for the domain

Output ONLY the markdown content for {filename}. Be thorough and specific.
"""

INDEX_PROMPT = """Create an index.md file for the skill pack "{name}" in the {domain} domain.
The pack contains these files:
{file_list}

The index should list every file with:
1. A one-line description
2. Key topics covered
3. Line number ranges for major sections (use approximate numbers)

Format as a markdown table and section headers."""


class SkillManager:
    def __init__(self):
        self.llm = LLMManager()

    async def generate(self, skill_pack_id: str) -> None:
        async with async_session_factory() as db:
            result = await db.execute(
                select(SkillPack).where(SkillPack.id == skill_pack_id)
            )
            pack = result.scalar_one_or_none()
            if not pack:
                log.error("Skill pack not found", skill_pack_id=skill_pack_id)
                return

            supabase = get_supabase_client()
            generated_files: list[str] = []

            for filename in PACK_FILES:
                content = await self._generate_file(
                    name=pack.name,
                    domain=pack.domain,
                    filename=filename,
                    tenant_id=pack.tenant_id,
                )
                storage_path = f"{pack.storage_prefix}/{filename}"
                try:
                    supabase.storage.from_("skill-packs").upload(
                        storage_path,
                        content.encode(),
                        file_options={"content-type": "text/markdown"},
                    )
                    generated_files.append(filename)
                    log.info("Skill file generated", pack=pack.name, file=filename)
                except Exception as exc:
                    log.warning("Skill file upload failed", file=filename, error=str(exc))

            # Generate index
            index_content = await self._generate_index(
                name=pack.name,
                domain=pack.domain,
                file_list="\n".join(f"- {f}" for f in generated_files),
                tenant_id=pack.tenant_id,
            )

            try:
                supabase.storage.from_("skill-packs").upload(
                    f"{pack.storage_prefix}/index.md",
                    index_content.encode(),
                    file_options={"content-type": "text/markdown"},
                )
            except Exception as exc:
                log.warning("Index upload failed", error=str(exc))

            pack.index_content = index_content
            await db.commit()
            log.info("Skill pack generation complete", pack_id=skill_pack_id)

    async def _generate_file(
        self, *, name: str, domain: str, filename: str, tenant_id: str
    ) -> str:
        return await self.llm.complete(
            messages=[
                {
                    "role": "user",
                    "content": GENERATION_PROMPT.format(
                        domain=domain, name=name, filename=filename
                    ),
                }
            ],
            tenant_id=tenant_id,
            purpose="skill_gen",
        )

    async def _generate_index(
        self, *, name: str, domain: str, file_list: str, tenant_id: str
    ) -> str:
        return await self.llm.complete(
            messages=[
                {
                    "role": "user",
                    "content": INDEX_PROMPT.format(
                        name=name, domain=domain, file_list=file_list
                    ),
                }
            ],
            tenant_id=tenant_id,
            purpose="skill_gen",
        )
