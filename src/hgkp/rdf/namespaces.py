from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import quote

from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import DCTERMS, OWL, PROV, RDF, RDFS, XSD


@dataclass
class HGKPNamespaceConfig:
    """Configuration for HGKP URI namespaces."""

    base_uri: str = "https://hgkp.io/"

    def __post_init__(self) -> None:
        if not self.base_uri.endswith("/"):
            self.base_uri += "/"


class HGKPNamespaces:
    """All namespace objects and URI builders for HGKP RDF output.

    All HGKP-specific namespaces are derived from base_uri so that
    deployments can mint URIs under their own domain.
    """

    def __init__(self, config: HGKPNamespaceConfig | None = None) -> None:
        self.config = config or HGKPNamespaceConfig()
        base = self.config.base_uri

        # HGKP vocabulary namespace — OWL classes and properties
        self.HGKP = Namespace(f"{base}vocab#")
        # Entity subject URIs
        self.HGKPE = Namespace(f"{base}entity/")
        # Predicate / property URIs
        self.HGKPP = Namespace(f"{base}property/")
        # Assertion resource URIs
        self.HGKKA = Namespace(f"{base}assertion/")
        # Ontology class URIs
        self.HGKKO = Namespace(f"{base}ontology/")
        # Controlled-vocabulary individuals
        self.HGKPSTATE = Namespace(f"{base}state/")
        self.HGKPSTORE = Namespace(f"{base}store/")
        self.HGKPET = Namespace(f"{base}evidence/")
        self.HGKPAD = Namespace(f"{base}decision/")

        # Standard namespaces re-exported for convenience
        self.PROV = PROV
        self.XSD = XSD
        self.RDF = RDF
        self.RDFS = RDFS
        self.OWL = OWL
        self.DCTERMS = DCTERMS

    # ------------------------------------------------------------------
    # URI builders
    # ------------------------------------------------------------------

    def entity_uri(self, subject: str) -> URIRef:
        """Subject entity URI — hgkpe:{percent_encoded_subject}."""
        return URIRef(str(self.HGKPE) + quote(subject, safe=""))

    def property_uri(self, predicate: str) -> URIRef:
        """Predicate property URI — hgkpp:{predicate}."""
        return self.HGKPP[predicate]

    def assertion_uri(self, assertion_id: str) -> URIRef:
        """Assertion resource URI — hgkka:{assertion_id}."""
        return self.HGKKA[assertion_id]

    def provenance_uri(self, assertion_id: str) -> URIRef:
        """Provenance activity URI — hgkka:{assertion_id}#prov (fragment)."""
        return URIRef(str(self.HGKKA[assertion_id]) + "#prov")

    def ontology_class_uri(self, domain: str, ontology_class: str) -> URIRef:
        """Ontology class URI — hgkko:{domain}/{percent_encoded_class}."""
        return URIRef(str(self.HGKKO) + domain + "/" + quote(ontology_class, safe=""))

    def graph_uri(self, domain: str) -> URIRef:
        """Named graph URI — {base}graph/{domain}."""
        return URIRef(self.config.base_uri + "graph/" + domain)

    def meta_graph_uri(self) -> URIRef:
        """Named graph URI for ontology metadata."""
        return URIRef(self.config.base_uri + "graph/meta")

    def actor_uri(self, actor_id: str) -> URIRef:
        """Actor URI.

        Maps 'agent:claude' → {base}agent/claude
        Maps 'user:alice@example.com' → {base}user/alice%40example.com
        """
        if ":" in actor_id:
            prefix, identifier = actor_id.split(":", 1)
            return URIRef(self.config.base_uri + prefix + "/" + quote(identifier, safe=""))
        return URIRef(self.config.base_uri + "actor/" + quote(actor_id, safe=""))

    def state_uri(self, state: str) -> URIRef:
        """KnowledgeState individual URI — {base}state/{state}."""
        return self.HGKPSTATE[state]

    def knowledge_store_uri(self, store: str) -> URIRef:
        """KnowledgeStore individual URI — {base}store/{store}."""
        return self.HGKPSTORE[store]

    def evidence_type_uri(self, evidence_type: str) -> URIRef:
        """EvidenceType individual URI — {base}evidence/{evidence_type}."""
        return self.HGKPET[evidence_type]

    def approval_decision_uri(self, decision: str) -> URIRef:
        """ApprovalDecision individual URI — {base}decision/{decision}."""
        return self.HGKPAD[decision]

    def bind_all(self, graph: Graph) -> None:
        """Bind all namespace prefixes to a graph for clean Turtle serialization."""
        graph.bind("hgkp", self.HGKP)
        graph.bind("hgkpe", self.HGKPE)
        graph.bind("hgkpp", self.HGKPP)
        graph.bind("hgkka", self.HGKKA)
        graph.bind("hgkko", self.HGKKO)
        graph.bind("hgkpstate", self.HGKPSTATE)
        graph.bind("hgkpstore", self.HGKPSTORE)
        graph.bind("hgkpet", self.HGKPET)
        graph.bind("hgkpad", self.HGKPAD)
        graph.bind("prov", PROV)
        graph.bind("xsd", XSD)
        graph.bind("rdfs", RDFS)
        graph.bind("owl", OWL)
        graph.bind("dcterms", DCTERMS)
