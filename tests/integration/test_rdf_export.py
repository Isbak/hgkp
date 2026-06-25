import pytest
from rdflib import Dataset
from rdflib.namespace import PROV

from hgkp.approval.engine import ApprovalEngine
from hgkp.approval.escalation import EscalationConfig
from hgkp.domain.enums import EvidenceType, KnowledgeState, KnowledgeStore
from hgkp.domain.provenance import Provenance
from hgkp.rdf.namespaces import HGKPNamespaces
from hgkp.rdf.tools import export_as_knowledge_graph
from hgkp.stores.memory import InMemoryKnowledgeStore


@pytest.fixture
async def engine() -> ApprovalEngine:
    store = InMemoryKnowledgeStore()
    return ApprovalEngine(store=store, config=EscalationConfig())


def _prov(**kwargs) -> Provenance:  # type: ignore[no-untyped-def]
    defaults: dict[str, object] = {
        "source_uri": "https://example.com/doc.pdf",
        "source_type": EvidenceType.DOCUMENT,
        "creator_id": "agent:claude",
        "confidence_score": 0.85,
        "extraction_method": "llm:test",
    }
    defaults.update(kwargs)
    return Provenance(**defaults)


@pytest.fixture
async def approved_assertion(engine: ApprovalEngine):  # type: ignore[no-untyped-def]
    a = await engine.submit_candidate(
        subject="ProductX",
        predicate="has_capability",
        object_value="realtime-sync",
        object_type="string",
        domain="product",
        ontology_class="Product.capability",
        knowledge_store=KnowledgeStore.INTERNAL,
        provenance=_prov(),
        candidate_state=KnowledgeState.CANDIDATE_LLM,
    )
    await engine.submit_for_review(a.id, actor_id="agent:claude")
    return await engine.approve(a.id, reviewer_id="user:alice", notes="Verified")


async def test_approved_assertion_appears_in_turtle(
    engine: ApprovalEngine, approved_assertion
) -> None:
    result = await export_as_knowledge_graph(engine=engine)
    assert result["assertion_count"] == 1
    assert result["triple_count"] > 0
    assert "ProductX" in result["data"]
    assert "has_capability" in result["data"]


async def test_sparql_query_retrieves_fact_triple(
    engine: ApprovalEngine, approved_assertion
) -> None:
    result = await export_as_knowledge_graph(engine=engine, rdf_format="turtle")
    cg = Dataset(default_union=True)
    cg.parse(data=result["data"], format="turtle")

    ns = HGKPNamespaces()
    s_uri = ns.entity_uri("ProductX")
    p_uri = ns.property_uri("has_capability")
    triples = list(cg.triples((s_uri, p_uri, None)))
    assert len(triples) == 1
    assert str(triples[0][2]) == "realtime-sync"


async def test_provenance_reviewer_uri_in_graph(engine: ApprovalEngine, approved_assertion) -> None:
    result = await export_as_knowledge_graph(engine=engine, include_provenance=True)
    cg = Dataset(default_union=True)
    cg.parse(data=result["data"], format="turtle")

    ns = HGKPNamespaces()
    reviewer_uri = ns.actor_uri("user:alice")
    triples = list(cg.triples((None, PROV.wasAttributedTo, reviewer_uri)))
    assert len(triples) >= 1


async def test_cross_domain_assertions_in_separate_graphs(engine: ApprovalEngine) -> None:
    a1 = await engine.submit_candidate(
        subject="ProductX",
        predicate="has_capability",
        object_value="sync",
        object_type="string",
        domain="product",
        ontology_class="Product",
        knowledge_store=KnowledgeStore.INTERNAL,
        provenance=_prov(),
        candidate_state=KnowledgeState.CANDIDATE_LLM,
    )
    await engine.submit_for_review(a1.id, actor_id="agent:claude")
    await engine.approve(a1.id, reviewer_id="user:alice")

    a2 = await engine.submit_candidate(
        subject="RiskA",
        predicate="likelihood",
        object_value=0.7,
        object_type="float",
        domain="risk",
        ontology_class="Risk",
        knowledge_store=KnowledgeStore.INTERNAL,
        provenance=_prov(),
        candidate_state=KnowledgeState.CANDIDATE_LLM,
    )
    await engine.submit_for_review(a2.id, actor_id="agent:claude")
    await engine.approve(a2.id, reviewer_id="user:alice")

    result = await export_as_knowledge_graph(engine=engine, rdf_format="trig")
    assert result["assertion_count"] == 2
    assert len(result["graph_uris"]) == 2
    graph_uri_strings = " ".join(result["graph_uris"])
    assert "product" in graph_uri_strings
    assert "risk" in graph_uri_strings


async def test_output_parses_as_valid_rdf(engine: ApprovalEngine, approved_assertion) -> None:
    _parse_fmt = {"n-triples": "nt"}
    for fmt in ("turtle", "n-triples", "json-ld"):
        result = await export_as_knowledge_graph(engine=engine, rdf_format=fmt)
        cg = Dataset(default_union=True)
        cg.parse(data=result["data"], format=_parse_fmt.get(fmt, fmt))
        assert sum(len(g) for g in cg.graphs()) > 0
