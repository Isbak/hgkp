import pytest

from hgkp.domain.enums import KnowledgeState
from hgkp.extraction.expert import ExpertExtractor


@pytest.mark.asyncio
async def test_expert_extractor_basic():
    extractor = ExpertExtractor()
    results = await extractor.extract(
        source="ignored",
        context={
            "subject": "ProductX",
            "predicate": "has_owner",
            "object_value": "team:platform",
            "object_type": "string",
            "confidence": 0.98,
        },
    )
    assert len(results) == 1
    assert results[0].subject == "ProductX"
    assert results[0].predicate == "has_owner"
    assert results[0].confidence == 0.98
    assert results[0].metadata["source"] == "expert_direct_entry"


@pytest.mark.asyncio
async def test_expert_extractor_uses_source_as_value():
    extractor = ExpertExtractor()
    results = await extractor.extract(
        source="team:platform",
        context={"subject": "ProductX", "predicate": "has_owner"},
    )
    assert len(results) == 1
    assert results[0].object_value == "team:platform"


@pytest.mark.asyncio
async def test_expert_extractor_missing_subject_returns_empty():
    extractor = ExpertExtractor()
    results = await extractor.extract(source="value", context={"predicate": "has_owner"})
    assert results == []


@pytest.mark.asyncio
async def test_expert_extractor_missing_predicate_returns_empty():
    extractor = ExpertExtractor()
    results = await extractor.extract(source="value", context={"subject": "ProductX"})
    assert results == []


def test_expert_extractor_candidate_state():
    assert ExpertExtractor().candidate_state == KnowledgeState.CANDIDATE_EXPERT
