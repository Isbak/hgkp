from __future__ import annotations

from typing import Any

from hgkp.domain.enums import KnowledgeState
from hgkp.extraction.base import ExtractionResult


class ExpertExtractor:
    """Wraps direct expert knowledge entry as CANDIDATE_EXPERT assertions.

    Experts provide structured assertions directly; this extractor normalises
    them into ExtractionResult objects so they flow through the same pipeline.
    """

    candidate_state = KnowledgeState.CANDIDATE_EXPERT

    async def extract(self, source: str, context: dict[str, Any]) -> list[ExtractionResult]:
        subject = context.get("subject", "")
        predicate = context.get("predicate", "")
        object_value = context.get("object_value", source)
        object_type = context.get("object_type", "string")
        confidence = float(context.get("confidence", 0.95))

        if not subject or not predicate:
            return []

        return [
            ExtractionResult(
                subject=subject,
                predicate=predicate,
                object_value=object_value,
                object_type=object_type,
                confidence=confidence,
                metadata={"source": "expert_direct_entry"},
            )
        ]
