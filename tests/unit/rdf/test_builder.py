import pytest
from rdflib import Dataset, Literal, URIRef
from rdflib.namespace import PROV, RDF, XSD

from hgkp.domain.assertion import KnowledgeAssertion
from hgkp.domain.enums import (
    ApprovalDecision,
    EvidenceType,
    KnowledgeState,
    KnowledgeStore,
    utcnow,
)
from hgkp.domain.provenance import Provenance
from hgkp.rdf.builder import AssertionGraphBuilder, object_to_rdf_node
from hgkp.rdf.namespaces import HGKPNamespaceConfig, HGKPNamespaces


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


def _make_approved(**kwargs) -> KnowledgeAssertion:  # type: ignore[no-untyped-def]
    prov = _make_prov(
        reviewer_id="user:alice",
        review_decision=ApprovalDecision.APPROVED,
        reviewed_at=utcnow(),
    )
    return _make_assertion(state=KnowledgeState.APPROVED, provenance=prov, **kwargs)


@pytest.fixture
def builder() -> AssertionGraphBuilder:
    return AssertionGraphBuilder()


@pytest.fixture
def ns() -> HGKPNamespaces:
    return HGKPNamespaces()


# ------------------------------------------------------------------
# object_to_rdf_node
# ------------------------------------------------------------------


def test_object_type_string_produces_xsd_string(ns: HGKPNamespaces) -> None:
    node = object_to_rdf_node("hello", "string", ns)
    assert isinstance(node, Literal)
    assert node.datatype == XSD.string


def test_object_type_float_produces_xsd_double(ns: HGKPNamespaces) -> None:
    node = object_to_rdf_node(0.95, "float", ns)
    assert isinstance(node, Literal)
    assert node.datatype == XSD.double


def test_object_type_integer_produces_xsd_integer(ns: HGKPNamespaces) -> None:
    node = object_to_rdf_node(42, "integer", ns)
    assert isinstance(node, Literal)
    assert node.datatype == XSD.integer


def test_object_type_boolean_true(ns: HGKPNamespaces) -> None:
    node = object_to_rdf_node(True, "boolean", ns)
    assert isinstance(node, Literal)
    assert node.datatype == XSD.boolean
    assert bool(node) is True


def test_object_type_boolean_false_string(ns: HGKPNamespaces) -> None:
    node = object_to_rdf_node("false", "boolean", ns)
    assert isinstance(node, Literal)
    assert node.datatype == XSD.boolean
    assert bool(node) is False


def test_object_type_entity_ref_produces_uri(ns: HGKPNamespaces) -> None:
    node = object_to_rdf_node("RelatedProduct", "entity_ref", ns)
    assert isinstance(node, URIRef)
    assert "RelatedProduct" in str(node)


def test_object_type_json_produces_literal(ns: HGKPNamespaces) -> None:
    node = object_to_rdf_node({"key": "val"}, "json", ns)
    assert isinstance(node, Literal)
    assert "key" in str(node)


def test_object_type_unknown_falls_back_to_string(ns: HGKPNamespaces) -> None:
    node = object_to_rdf_node("something", "custom_type", ns)
    assert isinstance(node, Literal)
    assert node.datatype == XSD.string


# ------------------------------------------------------------------
# AssertionGraphBuilder.build
# ------------------------------------------------------------------


def test_build_empty_list_produces_minimal_graph(builder: AssertionGraphBuilder) -> None:
    ds = builder.build([])
    # Only the meta graph with the owl:Ontology triple should exist
    total = sum(len(g) for g in ds.graphs())
    assert total <= 3


def test_build_single_assertion_in_product_graph(
    builder: AssertionGraphBuilder, ns: HGKPNamespaces
) -> None:
    a = _make_assertion(domain="product")
    ds = builder.build([a])
    product_graph = ds.graph(ns.graph_uri("product"))
    assert len(product_graph) > 0


def test_build_assertion_not_in_other_domain_graph(
    builder: AssertionGraphBuilder, ns: HGKPNamespaces
) -> None:
    a = _make_assertion(domain="product")
    ds = builder.build([a])
    risk_graph = ds.graph(ns.graph_uri("risk"))
    assert len(risk_graph) == 0


def test_build_two_domains_go_to_separate_graphs(
    builder: AssertionGraphBuilder, ns: HGKPNamespaces
) -> None:
    a_prod = _make_assertion(domain="product", subject="ProductX")
    a_risk = _make_assertion(
        domain="risk", subject="RiskA", predicate="likelihood", ontology_class="Risk"
    )
    ds = builder.build([a_prod, a_risk])
    assert len(ds.graph(ns.graph_uri("product"))) > 0
    assert len(ds.graph(ns.graph_uri("risk"))) > 0


def test_assertion_type_triple_present(builder: AssertionGraphBuilder, ns: HGKPNamespaces) -> None:
    a = _make_assertion()
    ds = builder.build([a])
    g = ds.graph(ns.graph_uri("product"))
    a_uri = ns.assertion_uri(a.id)
    assert (a_uri, RDF.type, ns.HGKP.KnowledgeAssertion) in g


def test_prov_entity_type_triple_present(
    builder: AssertionGraphBuilder, ns: HGKPNamespaces
) -> None:
    a = _make_assertion()
    ds = builder.build([a])
    g = ds.graph(ns.graph_uri("product"))
    a_uri = ns.assertion_uri(a.id)
    assert (a_uri, RDF.type, PROV.Entity) in g


def test_primary_content_triple(builder: AssertionGraphBuilder, ns: HGKPNamespaces) -> None:
    a = _make_assertion(
        subject="ProductX",
        predicate="has_capability",
        object_value="realtime-sync",
        object_type="string",
    )
    ds = builder.build([a])
    g = ds.graph(ns.graph_uri("product"))
    s = ns.entity_uri("ProductX")
    p = ns.property_uri("has_capability")
    assert (s, p, Literal("realtime-sync", datatype=XSD.string)) in g


def test_include_provenance_false_omits_prov_triples(
    builder: AssertionGraphBuilder, ns: HGKPNamespaces
) -> None:
    a = _make_assertion()
    ds = builder.build([a], include_provenance=False)
    g = ds.graph(ns.graph_uri("product"))
    prov_predicates = [t for t in g if str(t[1]).startswith(str(PROV))]
    assert len(prov_predicates) == 0


def test_tags_produce_triples(builder: AssertionGraphBuilder, ns: HGKPNamespaces) -> None:
    a = _make_assertion()
    a.tags = ["alpha", "beta"]
    ds = builder.build([a])
    g = ds.graph(ns.graph_uri("product"))
    a_uri = ns.assertion_uri(a.id)
    tag_triples = list(g.triples((a_uri, ns.HGKP.tag, None)))
    assert len(tag_triples) == 2


def test_namespace_prefixes_bound_in_turtle(builder: AssertionGraphBuilder) -> None:
    a = _make_assertion()
    ds = builder.build([a])
    turtle = ds.serialize(format="turtle")
    assert "@prefix hgkp:" in turtle
    assert "@prefix hgkpe:" in turtle


def test_round_trip_turtle_parse(builder: AssertionGraphBuilder) -> None:
    a = _make_assertion()
    ds = builder.build([a])
    turtle = ds.serialize(format="turtle")
    reparsed = Dataset(default_union=True)
    reparsed.parse(data=turtle, format="turtle")
    original_count = sum(len(g) for g in ds.graphs())
    reparsed_count = sum(len(g) for g in reparsed.graphs())
    assert reparsed_count == original_count


def test_custom_base_uri_reflected_in_output() -> None:
    config = HGKPNamespaceConfig(base_uri="https://k.example.com/")
    b = AssertionGraphBuilder(config=config)
    a = _make_assertion()
    ds = b.build([a])
    turtle = ds.serialize(format="turtle")
    assert "k.example.com" in turtle
