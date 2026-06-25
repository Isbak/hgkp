import pytest

from hgkp.rdf.namespaces import HGKPNamespaceConfig, HGKPNamespaces


@pytest.fixture
def ns() -> HGKPNamespaces:
    return HGKPNamespaces()


def test_default_base_uri_entity_prefix(ns: HGKPNamespaces) -> None:
    assert str(ns.HGKPE).startswith("https://hgkp.io/entity/")


def test_default_base_uri_vocab_prefix(ns: HGKPNamespaces) -> None:
    assert str(ns.HGKP).startswith("https://hgkp.io/vocab")


def test_custom_base_uri_propagates() -> None:
    config = HGKPNamespaceConfig(base_uri="https://knowledge.example.com/")
    custom_ns = HGKPNamespaces(config)
    assert str(custom_ns.HGKPE).startswith("https://knowledge.example.com/entity/")
    assert str(custom_ns.HGKPP).startswith("https://knowledge.example.com/property/")


def test_base_uri_trailing_slash_added() -> None:
    config = HGKPNamespaceConfig(base_uri="https://hgkp.io")
    assert config.base_uri.endswith("/")


def test_entity_uri_plain(ns: HGKPNamespaces) -> None:
    uri = ns.entity_uri("ProductX")
    assert str(uri) == "https://hgkp.io/entity/ProductX"


def test_entity_uri_url_encodes_spaces(ns: HGKPNamespaces) -> None:
    uri = ns.entity_uri("Risk A")
    assert str(uri) == "https://hgkp.io/entity/Risk%20A"


def test_predicate_uri_snake_case(ns: HGKPNamespaces) -> None:
    uri = ns.property_uri("has_capability")
    assert str(uri) == "https://hgkp.io/property/has_capability"


def test_assertion_uri_contains_ulid(ns: HGKPNamespaces) -> None:
    ulid = "01HV2C3D4E5F6G7H8J9K0M1N2P"
    uri = ns.assertion_uri(ulid)
    assert ulid in str(uri)
    assert str(uri).startswith("https://hgkp.io/assertion/")


def test_provenance_uri_fragment(ns: HGKPNamespaces) -> None:
    ulid = "01HV2C3D4E5F6G7H8J9K0M1N2P"
    prov_uri = ns.provenance_uri(ulid)
    assert str(prov_uri).endswith("#prov")
    assert ulid in str(prov_uri)


def test_ontology_class_uri_dot_hierarchy(ns: HGKPNamespaces) -> None:
    uri = ns.ontology_class_uri("product", "Product.capability")
    assert str(uri) == "https://hgkp.io/ontology/product/Product.capability"


def test_graph_uri_domain(ns: HGKPNamespaces) -> None:
    uri = ns.graph_uri("product")
    assert str(uri) == "https://hgkp.io/graph/product"


def test_actor_uri_agent_prefix(ns: HGKPNamespaces) -> None:
    uri = ns.actor_uri("agent:claude")
    assert str(uri) == "https://hgkp.io/agent/claude"


def test_actor_uri_user_email_encoded(ns: HGKPNamespaces) -> None:
    uri = ns.actor_uri("user:alice@example.com")
    assert "alice%40example.com" in str(uri)
    assert str(uri).startswith("https://hgkp.io/user/")


def test_state_uri(ns: HGKPNamespaces) -> None:
    uri = ns.state_uri("APPROVED")
    assert str(uri) == "https://hgkp.io/state/APPROVED"


def test_knowledge_store_uri(ns: HGKPNamespaces) -> None:
    uri = ns.knowledge_store_uri("INTERNAL")
    assert str(uri) == "https://hgkp.io/store/INTERNAL"


def test_evidence_type_uri(ns: HGKPNamespaces) -> None:
    uri = ns.evidence_type_uri("DOCUMENT")
    assert str(uri) == "https://hgkp.io/evidence/DOCUMENT"


def test_approval_decision_uri(ns: HGKPNamespaces) -> None:
    uri = ns.approval_decision_uri("APPROVED")
    assert str(uri) == "https://hgkp.io/decision/APPROVED"
