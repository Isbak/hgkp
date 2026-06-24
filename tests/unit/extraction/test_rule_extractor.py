import pytest

from hgkp.domain.enums import KnowledgeState
from hgkp.extraction.base import ExtractionResult
from hgkp.extraction.rule import RuleExtractor


def _contains_word_rule(text: str, context: dict) -> list[ExtractionResult]:
    keyword = context.get("keyword", "")
    if keyword and keyword.lower() in text.lower():
        return [
            ExtractionResult(
                subject=context.get("subject", "unknown"),
                predicate="mentions",
                object_value=keyword,
                object_type="string",
                confidence=0.95,
            )
        ]
    return []


@pytest.mark.asyncio
async def test_rule_extractor_runs_registered_rules():
    extractor = RuleExtractor()
    extractor.register("contains_word", _contains_word_rule)

    results = await extractor.extract(
        "The product supports real-time sync capabilities.",
        {"keyword": "real-time", "subject": "ProductX"},
    )
    assert len(results) == 1
    assert results[0].predicate == "mentions"
    assert results[0].object_value == "real-time"
    assert results[0].confidence == 0.95


@pytest.mark.asyncio
async def test_rule_extractor_returns_empty_when_no_match():
    extractor = RuleExtractor()
    extractor.register("contains_word", _contains_word_rule)
    results = await extractor.extract("No relevant content here.", {"keyword": "real-time"})
    assert results == []


@pytest.mark.asyncio
async def test_rule_extractor_no_rules_returns_empty():
    extractor = RuleExtractor()
    results = await extractor.extract("Any text", {})
    assert results == []


def test_rule_extractor_candidate_state():
    extractor = RuleExtractor()
    assert extractor.candidate_state == KnowledgeState.CANDIDATE_RULE


@pytest.mark.asyncio
async def test_multiple_rules_aggregate_results():
    def rule_a(text: str, ctx: dict) -> list[ExtractionResult]:
        return [ExtractionResult("X", "p1", "v1", "string", 0.9)]

    def rule_b(text: str, ctx: dict) -> list[ExtractionResult]:
        return [ExtractionResult("X", "p2", "v2", "string", 0.8)]

    extractor = RuleExtractor()
    extractor.register("rule_a", rule_a)
    extractor.register("rule_b", rule_b)

    results = await extractor.extract("text", {})
    assert len(results) == 2
    predicates = {r.predicate for r in results}
    assert predicates == {"p1", "p2"}
