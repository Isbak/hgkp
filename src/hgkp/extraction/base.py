from __future__ import annotations

from typing import Any, Protocol

from hgkp.domain.enums import KnowledgeState


class ExtractionResult:
    """Container for a single candidate assertion produced by an extractor."""

    __slots__ = ("confidence", "metadata", "object_type", "object_value", "predicate", "subject")

    def __init__(
        self,
        subject: str,
        predicate: str,
        object_value: Any,
        object_type: str,
        confidence: float,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self.subject = subject
        self.predicate = predicate
        self.object_value = object_value
        self.object_type = object_type
        self.confidence = confidence
        self.metadata = metadata or {}


class AbstractExtractor(Protocol):
    """Protocol for all extractors that generate candidate knowledge."""

    candidate_state: KnowledgeState

    async def extract(self, source: str, context: dict[str, Any]) -> list[ExtractionResult]: ...
