from __future__ import annotations

from collections.abc import Callable
from typing import Any

from hgkp.domain.enums import KnowledgeState
from hgkp.extraction.base import ExtractionResult

# A rule is a callable that takes (source_text, context) and returns zero or more results.
RuleFn = Callable[[str, dict[str, Any]], list[ExtractionResult]]


class RuleExtractor:
    """Generates CANDIDATE_RULE assertions by applying registered rule functions."""

    candidate_state = KnowledgeState.CANDIDATE_RULE

    def __init__(self) -> None:
        self._rules: list[tuple[str, RuleFn]] = []

    def register(self, name: str, fn: RuleFn) -> None:
        """Register a rule function by name."""
        self._rules.append((name, fn))

    async def extract(self, source: str, context: dict[str, Any]) -> list[ExtractionResult]:
        results: list[ExtractionResult] = []
        for _name, rule_fn in self._rules:
            results.extend(rule_fn(source, context))
        return results
