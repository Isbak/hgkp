import pytest

from hgkp.approval.engine import ApprovalEngine
from hgkp.approval.escalation import EscalationConfig
from hgkp.domain.enums import EvidenceType, KnowledgeState, KnowledgeStore
from hgkp.domain.provenance import Provenance
from hgkp.rdf.tools import export_as_knowledge_graph
from hgkp.stores.memory import InMemoryKnowledgeStore


@pytest.fixture
async def engine() -> ApprovalEngine:
    store = InMemoryKnowledgeStore()
    return ApprovalEngine(store=store, config=EscalationConfig())


@pytest.fixture
async def approved_engine(engine: ApprovalEngine) -> ApprovalEngine:
    """Engine pre-loaded with one approved assertion."""
    prov = Provenance(
        source_uri="https://example.com/doc.pdf",
        source_type=EvidenceType.DOCUMENT,
        creator_id="agent:claude",
        confidence_score=0.85,
        extraction_method="llm:test",
    )
    a = await engine.submit_candidate(
        subject="ProductX",
        predicate="has_capability",
        object_value="realtime-sync",
        object_type="string",
        domain="product",
        ontology_class="Product.capability",
        knowledge_store=KnowledgeStore.INTERNAL,
        provenance=prov,
        candidate_state=KnowledgeState.CANDIDATE_LLM,
    )
    await engine.submit_for_review(a.id, actor_id="agent:claude")
    await engine.approve(a.id, reviewer_id="user:alice")
    return engine


async def test_export_returns_required_keys(approved_engine: ApprovalEngine) -> None:
    result = await export_as_knowledge_graph(engine=approved_engine)
    assert "format" in result
    assert "assertion_count" in result
    assert "triple_count" in result
    assert "graph_uris" in result
    assert "data" in result


async def test_export_empty_store_no_error(engine: ApprovalEngine) -> None:
    result = await export_as_knowledge_graph(engine=engine)
    assert result["assertion_count"] == 0
    assert result["triple_count"] >= 0


async def test_export_only_approved_by_default(approved_engine: ApprovalEngine) -> None:
    prov = Provenance(
        source_uri="https://example.com/doc2.pdf",
        source_type=EvidenceType.DOCUMENT,
        creator_id="agent:claude",
        confidence_score=0.70,
        extraction_method="llm:test",
    )
    await approved_engine.submit_candidate(
        subject="ProductY",
        predicate="has_owner",
        object_value="bob",
        object_type="string",
        domain="product",
        ontology_class="Product",
        knowledge_store=KnowledgeStore.INTERNAL,
        provenance=prov,
        candidate_state=KnowledgeState.CANDIDATE_LLM,
    )
    result = await export_as_knowledge_graph(engine=approved_engine)
    assert result["assertion_count"] == 1
    assert "ProductY" not in result["data"]


async def test_export_state_filter_comma_separated(approved_engine: ApprovalEngine) -> None:
    prov = Provenance(
        source_uri="https://example.com/doc3.pdf",
        source_type=EvidenceType.DOCUMENT,
        creator_id="agent:claude",
        confidence_score=0.70,
        extraction_method="llm:test",
    )
    a = await approved_engine.submit_candidate(
        subject="ProductZ",
        predicate="has_owner",
        object_value="carol",
        object_type="string",
        domain="product",
        ontology_class="Product",
        knowledge_store=KnowledgeStore.INTERNAL,
        provenance=prov,
        candidate_state=KnowledgeState.CANDIDATE_LLM,
    )
    await approved_engine.submit_for_review(a.id, actor_id="agent:claude")
    result = await export_as_knowledge_graph(
        engine=approved_engine, state_filter="APPROVED,UNDER_REVIEW"
    )
    assert result["assertion_count"] == 2


async def test_export_domain_filter(approved_engine: ApprovalEngine) -> None:
    prov = Provenance(
        source_uri="https://example.com/risk.pdf",
        source_type=EvidenceType.DOCUMENT,
        creator_id="agent:claude",
        confidence_score=0.80,
        extraction_method="llm:test",
    )
    a = await approved_engine.submit_candidate(
        subject="RiskA",
        predicate="likelihood",
        object_value=0.7,
        object_type="float",
        domain="risk",
        ontology_class="Risk",
        knowledge_store=KnowledgeStore.INTERNAL,
        provenance=prov,
        candidate_state=KnowledgeState.CANDIDATE_LLM,
    )
    await approved_engine.submit_for_review(a.id, actor_id="agent:claude")
    await approved_engine.approve(a.id, reviewer_id="user:alice")

    result = await export_as_knowledge_graph(engine=approved_engine, domain="product")
    assert result["assertion_count"] == 1
    assert "RiskA" not in result["data"]


async def test_export_turtle_format_has_prefixes(approved_engine: ApprovalEngine) -> None:
    result = await export_as_knowledge_graph(engine=approved_engine, rdf_format="turtle")
    assert result["format"] == "turtle"
    assert "@prefix" in result["data"]


async def test_export_ntriples_format(approved_engine: ApprovalEngine) -> None:
    result = await export_as_knowledge_graph(engine=approved_engine, rdf_format="n-triples")
    assert result["format"] == "n-triples"
    assert "<" in result["data"]


async def test_export_unsupported_format_raises(approved_engine: ApprovalEngine) -> None:
    with pytest.raises(ValueError, match="Unsupported format"):
        await export_as_knowledge_graph(engine=approved_engine, rdf_format="csv")


async def test_export_unknown_state_raises(approved_engine: ApprovalEngine) -> None:
    with pytest.raises(ValueError, match="Unknown state"):
        await export_as_knowledge_graph(engine=approved_engine, state_filter="NOT_A_STATE")
