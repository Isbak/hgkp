import pytest

from hgkp.domain.enums import ApprovalDecision, EvidenceType
from hgkp.domain.provenance import Provenance


def _make_provenance(**kwargs) -> Provenance:
    defaults: dict = {
        "source_uri": "https://test.example/doc",
        "source_type": EvidenceType.DOCUMENT,
        "creator_id": "user:alice",
        "confidence_score": 0.85,
        "extraction_method": "llm:claude-sonnet-4-6",
    }
    return Provenance(**{**defaults, **kwargs})


def test_provenance_is_frozen():
    from pydantic import ValidationError

    p = _make_provenance()
    with pytest.raises((ValidationError, TypeError)):
        p.creator_id = "user:other"  # type: ignore[misc]


def test_confidence_score_range_validation():
    with pytest.raises(ValueError):
        _make_provenance(confidence_score=1.1)
    with pytest.raises(ValueError):
        _make_provenance(confidence_score=-0.1)


def test_confidence_score_boundary_values():
    p0 = _make_provenance(confidence_score=0.0)
    assert p0.confidence_score == 0.0
    p1 = _make_provenance(confidence_score=1.0)
    assert p1.confidence_score == 1.0


def test_with_review_returns_new_instance():
    p = _make_provenance()
    reviewed = p.with_review(
        reviewer_id="user:bob",
        decision=ApprovalDecision.APPROVED,
        notes="Looks good",
    )
    assert reviewed.reviewer_id == "user:bob"
    assert reviewed.review_decision == ApprovalDecision.APPROVED
    assert reviewed.review_notes == "Looks good"
    # original unchanged (frozen model)
    assert p.reviewer_id is None


def test_version_defaults_to_one():
    p = _make_provenance()
    assert p.version == 1


def test_id_is_set_automatically():
    p = _make_provenance()
    assert p.id is not None
    assert len(p.id) == 26
