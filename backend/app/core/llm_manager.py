"""LLM Manager — unified LiteLLM wrapper with streaming, retries, and usage tracking."""
from __future__ import annotations

import asyncio
from typing import AsyncGenerator

import litellm
import structlog
from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import get_settings
from app.observability.usage import record_usage

log = structlog.get_logger(__name__)

# Disable litellm verbose logging
litellm.set_verbose = False


class LLMManager:
    def __init__(self):
        self.settings = get_settings()
        # Set API keys from settings
        if self.settings.anthropic_api_key:
            litellm.anthropic_key = self.settings.anthropic_api_key
        if self.settings.openai_api_key:
            litellm.openai_key = self.settings.openai_api_key

    async def complete(
        self,
        messages: list[dict],
        model: str | None = None,
        *,
        tenant_id: str = "",
        run_id: str | None = None,
        task_id: str | None = None,
        purpose: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        response_format: dict | None = None,
    ) -> str:
        """Non-streaming completion with retries and usage tracking."""
        model = model or self.settings.default_model

        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(3),
            wait=wait_exponential(multiplier=1, min=2, max=30),
            retry=retry_if_exception_type((litellm.RateLimitError, litellm.APIConnectionError)),
            reraise=True,
        ):
            with attempt:
                kwargs: dict = dict(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                if response_format:
                    kwargs["response_format"] = response_format

                response = await litellm.acompletion(**kwargs)

        content = response.choices[0].message.content or ""
        usage = response.usage

        if tenant_id and usage:
            cost = litellm.completion_cost(completion_response=response)
            asyncio.create_task(
                record_usage(
                    tenant_id=tenant_id,
                    model=model,
                    tokens_in=usage.prompt_tokens,
                    tokens_out=usage.completion_tokens,
                    cost_usd=cost,
                    run_id=run_id,
                    task_id=task_id,
                    purpose=purpose,
                )
            )

        return content

    async def stream(
        self,
        messages: list[dict],
        model: str | None = None,
        *,
        tenant_id: str = "",
        run_id: str | None = None,
        purpose: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> AsyncGenerator[str, None]:
        """Streaming completion — yields text chunks."""
        model = model or self.settings.default_model

        response = await litellm.acompletion(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )

        tokens_in = 0
        tokens_out = 0
        async for chunk in response:
            delta = chunk.choices[0].delta
            if delta and delta.content:
                tokens_out += 1
                yield delta.content

        if tenant_id:
            asyncio.create_task(
                record_usage(
                    tenant_id=tenant_id,
                    model=model,
                    tokens_in=tokens_in,
                    tokens_out=tokens_out,
                    cost_usd=0.0,  # approximate; exact cost needs full token count
                    run_id=run_id,
                    purpose=purpose,
                )
            )

    async def embed(self, text: str, model: str = "text-embedding-3-small") -> list[float]:
        """Generate an embedding vector."""
        response = await litellm.aembedding(model=model, input=[text])
        return response.data[0]["embedding"]

    async def complete_json(
        self,
        messages: list[dict],
        model: str | None = None,
        **kwargs,
    ) -> dict:
        """Completion that parses JSON output."""
        import json

        # Request JSON output
        content = await self.complete(
            messages=messages,
            model=model or self.settings.default_model,
            response_format={"type": "json_object"},
            **kwargs,
        )
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            # Fall back: extract JSON from markdown code block
            import re
            match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", content, re.DOTALL)
            if match:
                return json.loads(match.group(1))
            raise
