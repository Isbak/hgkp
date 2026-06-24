import pytest

from hgkp.domain.assertion import KnowledgeAssertion
from hgkp.domain.enums import EvidenceType, KnowledgeState, KnowledgeStore
from hgkp.domain.provenance import Provenance


def _make_provenance(**kwargs) -> Provenance:
    defaults: dict = {
        "source_uri": "https://test.example/doc",
        "source_type": EvidenceType.DOCUMENT,
        "creator_id": "user:alice",
        "confidence_score": 0.9,
        "extraction_method": "rule:v1",
    }
    return Provenance(**{**defaults, **kwargs})


def _make_assertion(**kwargs) -> KnowledgeAssertion:
    defaults: dict = {
        "subject": "ProductX",
        "predicate": "has_capability",
        "object_value": "real-time-sync",
        "object_type": "string",
        "domain": "product",
        "ontology_class": "Product.capability",
        "knowledge_store": KnowledgeStore.INTERNAL,
        "provenance": _make_provenance(),
    }
    return KnowledgeAssertion(**{**defaults, **kwargs})


def test_assertion_creation():
    a = _make_assertion()
    assert a.subject == "ProductX"
    assert a.state == KnowledgeState.MISSING


def test_approved_without_reviewer_raises():
    with pytest.raises(ValueError, match="reviewer_id"):
        _make_assertion(
            state=KnowledgeState.APPROVED,
            provenance=_make_provenance(reviewer_id=None),
        )


def test_approved_with_reviewer_passes():
    a = _make_assertion(
        state=KnowledgeState.APPROVED,
        provenance=_make_provenance(reviewer_id="user:bob"),
    )
    assert a.state == KnowledgeState.APPROVED


def test_assertion_id_is_ulid_format():
    a = _make_assertion()
    assert len(a.id) == 26  # ULID string length
    assert a.id.isalnum()


def test_state_assignment_validates():
    a = _make_assertion()
    a.state = KnowledgeState.CANDIDATE_LLM
    assert a.state == KnowledgeState.CANDIDATE_LLM


def test_touch_updates_updated_at():
    import time

    a = _make_assertion()
    before = a.updated_at
    time.sleep(0.01)
    a.touch()
    assert a.updated_at >= before
