import pytest
from rdflib import Literal, URIRef
from rdflib.namespace import PROV, XSD

from hgkp.domain.assertion import KnowledgeAssertion
from hgkp.domain.enums import (
    ApprovalDecision,
    EvidenceType,
    KnowledgeState,
    KnowledgeStore,
    utcnow,
)
from hgkp.domain.provenance import Provenance
from hgkp.rdf.namespaces import HGKPNamespaces
from hgkp.rdf.provenance import prov_triples


def _make_prov(**kwargs) -> Provenance:  # type: ignore[no-untyped-def]
    defaults: dict[str, object] = {
        "source_uri": "https://example.com/doc.pdf",
        "source_type": EvidenceType.DOCUMENT,
        "creator_id": "agent:claude",
        "confidence_score": 0.85,
        "extraction_method": "llm:test",
    }
    defaults.update(kwargs)
    return Provenance(**defaults)


def _make_assertion(**kwargs) -> KnowledgeAssertion:  # type: ignore[no-untyped-def]
    defaults: dict[str, object] = {
        "subject": "ProductX",
        "predicate": "has_capability",
        "object_value": "realtime-sync",
        "object_type": "string",
        "domain": "product",
        "ontology_class": "Product.capability",
        "knowledge_store": KnowledgeStore.INTERNAL,
        "state": KnowledgeState.CANDIDATE_LLM,
        "provenance": _make_prov(),
    }
    defaults.update(kwargs)
    return KnowledgeAssertion(**defaults)


@pytest.fixture
def ns() -> HGKPNamespaces:
    return HGKPNamespaces()


def test_prov_generated_by_triple_present(ns: HGKPNamespaces) -> None:
    a = _make_assertion()
    quads = prov_triples(a, ns)
    predicates = [q[1] for q in quads]
    assert PROV.wasGeneratedBy in predicates


def test_prov_attributed_to_creator(ns: HGKPNamespaces) -> None:
    a = _make_assertion()
    quads = prov_triples(a, ns)
    creator_uri = ns.actor_uri("agent:claude")
    objects = [q[2] for q in quads]
    assert creator_uri in objects


def test_prov_confidence_score_is_double_literal(ns: HGKPNamespaces) -> None:
    a = _make_assertion()
    quads = prov_triples(a, ns)
    confidence_nodes = [
        q[2]
        for q in quads
        if isinstance(q[2], Literal)
        and q[2].datatype == XSD.double
        and abs(float(q[2]) - 0.85) < 1e-6
    ]
    assert len(confidence_nodes) > 0


def test_prov_activity_has_started_at_time(ns: HGKPNamespaces) -> None:
    a = _make_assertion()
    quads = prov_triples(a, ns)
    predicates = [q[1] for q in quads]
    assert PROV.startedAtTime in predicates


def test_review_triples_absent_when_not_reviewed(ns: HGKPNamespaces) -> None:
    a = _make_assertion()
    quads = prov_triples(a, ns)
    predicates = [str(q[1]) for q in quads]
    assert str(ns.HGKP.reviewedBy) not in predicates
    assert str(PROV.endedAtTime) not in predicates


def test_review_triples_present_after_approval(ns: HGKPNamespaces) -> None:
    reviewed_prov = _make_prov(
        reviewer_id="user:alice",
        review_decision=ApprovalDecision.APPROVED,
        reviewed_at=utcnow(),
    )
    a = _make_assertion(
        state=KnowledgeState.APPROVED,
        provenance=reviewed_prov,
    )
    quads = prov_triples(a, ns)
    predicates = [str(q[1]) for q in quads]
    assert str(ns.HGKP.reviewedBy) in predicates
    assert str(ns.HGKP.reviewDecision) in predicates
    assert str(PROV.endedAtTime) in predicates


def test_evidence_references_produce_derived_from_triples(ns: HGKPNamespaces) -> None:
    prov = _make_prov(evidence_references=["chunk-1", "chunk-2"])
    a = _make_assertion(provenance=prov)
    quads = prov_triples(a, ns)
    derived_from_quads = [q for q in quads if q[1] == PROV.wasDerivedFrom]
    assert len(derived_from_quads) == 2


def test_was_revision_of_present_when_parent_set(ns: HGKPNamespaces) -> None:
    parent_id = "01HV2C3D4E5F6G7H8J9K0M1N2P"
    prov = _make_prov(parent_assertion_id=parent_id)
    a = _make_assertion(provenance=prov)
    quads = prov_triples(a, ns)
    revision_quads = [q for q in quads if q[1] == PROV.wasRevisionOf]
    assert len(revision_quads) == 1
    assert str(revision_quads[0][2]) == str(ns.assertion_uri(parent_id))


def test_non_http_source_uri_becomes_string_literal(ns: HGKPNamespaces) -> None:
    prov = _make_prov(source_uri="expert-knowledge")
    a = _make_assertion(provenance=prov)
    quads = prov_triples(a, ns)
    source_quads = [q for q in quads if q[1] == ns.HGKP.sourceUri]
    assert len(source_quads) == 1
    assert isinstance(source_quads[0][2], Literal)


def test_https_source_uri_becomes_uri_ref(ns: HGKPNamespaces) -> None:
    a = _make_assertion()
    quads = prov_triples(a, ns)
    source_quads = [q for q in quads if q[1] == ns.HGKP.sourceUri]
    assert len(source_quads) == 1
    assert isinstance(source_quads[0][2], URIRef)
