from __future__ import annotations

import json
from typing import Any

from hgkp.domain.enums import KnowledgeState
from hgkp.extraction.base import ExtractionResult

_SYSTEM_PROMPT = """\
You are a knowledge extraction assistant. Extract structured knowledge assertions
from the provided source text and return them as a JSON array.

Each assertion must have:
- subject: the entity being described (string)
- predicate: the relationship or property (string)
- object_value: the value (string, number, or object)
- object_type: one of "string", "float", "integer", "boolean", "json"
- confidence: float between 0.0 and 1.0

Return ONLY valid JSON, no other text.
"""


class LLMExtractor:
    """Generates CANDIDATE_LLM assertions using the Anthropic API.

    Requires hgkp[anthropic] to be installed.
    """

    candidate_state = KnowledgeState.CANDIDATE_LLM

    def __init__(self, model: str = "claude-sonnet-4-6", max_tokens: int = 2048) -> None:
        try:
            from anthropic import AsyncAnthropic

            self._client = AsyncAnthropic()
        except ImportError as exc:
            raise ImportError(
                "anthropic is required for LLMExtractor. Install with: pip install hgkp[anthropic]"
            ) from exc
        self._model = model
        self._max_tokens = max_tokens

    async def extract(self, source: str, context: dict[str, Any]) -> list[ExtractionResult]:
        domain = context.get("domain", "general")
        prompt = (
            f"Domain: {domain}\n\nExtract knowledge assertions from the following text:\n\n{source}"
        )

        response = await self._client.messages.create(
            model=self._model,
            max_tokens=self._max_tokens,
            system=_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )

        text_block = next((block for block in response.content if hasattr(block, "text")), None)
        if text_block is None:
            return []
        raw = str(getattr(text_block, "text", "")).strip()
        try:
            items: list[dict[str, Any]] = json.loads(raw)
        except json.JSONDecodeError:
            return []

        results = []
        for item in items:
            try:
                results.append(
                    ExtractionResult(
                        subject=str(item["subject"]),
                        predicate=str(item["predicate"]),
                        object_value=item["object_value"],
                        object_type=str(item.get("object_type", "string")),
                        confidence=float(item.get("confidence", 0.75)),
                        metadata={"model": self._model},
                    )
                )
            except (KeyError, TypeError, ValueError):
                continue

        return results
