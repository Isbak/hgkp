from __future__ import annotations

import json
from typing import Any

from rdflib import Dataset, Literal, URIRef
from rdflib.namespace import DCTERMS, OWL, PROV, RDF, XSD

from hgkp.domain.assertion import KnowledgeAssertion
from hgkp.rdf.namespaces import HGKPNamespaceConfig, HGKPNamespaces
from hgkp.rdf.provenance import prov_triples


def object_to_rdf_node(
    object_value: Any,
    object_type: str,
    ns: HGKPNamespaces,
) -> URIRef | Literal:
    """Map an HGKP object_value + object_type pair to an RDF node.

    entity_ref values become URIRef entity nodes; all other types become
    typed Literals using the closest XSD datatype.
    """
    match object_type:
        case "string":
            return Literal(str(object_value), datatype=XSD.string)
        case "float":
            return Literal(float(object_value), datatype=XSD.double)
        case "integer":
            return Literal(int(object_value), datatype=XSD.integer)
        case "boolean":
            if isinstance(object_value, bool):
                bool_val = object_value
            else:
                bool_val = str(object_value).lower() in ("true", "1", "yes")
            return Literal(bool_val, datatype=XSD.boolean)
        case "entity_ref":
            return ns.entity_uri(str(object_value))
        case "json":
            json_str = (
                object_value
                if isinstance(object_value, str)
                else json.dumps(object_value, ensure_ascii=False)
            )
            return Literal(json_str, datatype=RDF.JSON)
        case _:
            return Literal(str(object_value), datatype=XSD.string)


class AssertionGraphBuilder:
    """Builds an RDF Dataset from HGKP KnowledgeAssertions.

    Each domain gets its own named graph. Provenance is expressed using PROV-O.
    A meta graph holds the owl:Ontology declaration.

    Usage::

        builder = AssertionGraphBuilder()
        ds = builder.build(assertions)
        print(ds.serialize(format="trig"))
    """

    def __init__(self, config: HGKPNamespaceConfig | None = None) -> None:
        self._ns = HGKPNamespaces(config)

    @property
    def ns(self) -> HGKPNamespaces:
        return self._ns

    def build(
        self,
        assertions: list[KnowledgeAssertion],
        include_provenance: bool = True,
    ) -> Dataset:
        """Build a Dataset from a list of assertions.

        Args:
            assertions: Assertions to include. Callers are responsible for
                pre-filtering to the desired states (e.g., APPROVED only).
            include_provenance: When True, PROV-O triples are added alongside
                each assertion. Disable for lightweight content-only graphs.

        Returns:
            A Dataset with one named graph per domain, plus a meta graph
            holding the ontology import declaration.
        """
        ds = Dataset(default_union=True)
        self._ns.bind_all(ds)

        # Meta graph — ontology import so RDF consumers can find the vocabulary
        meta_g = ds.graph(self._ns.meta_graph_uri())
        ontology_uri = URIRef(self._ns.config.base_uri + "vocab")
        meta_g.add((ontology_uri, RDF.type, OWL.Ontology))

        for assertion in assertions:
            self._add_assertion(ds, assertion, include_provenance)

        return ds

    def _add_assertion(
        self,
        ds: Dataset,
        assertion: KnowledgeAssertion,
        include_provenance: bool,
    ) -> None:
        ns = self._ns
        g_uri = ns.graph_uri(assertion.domain)
        g = ds.graph(g_uri)

        a_uri = ns.assertion_uri(assertion.id)
        s_uri = ns.entity_uri(assertion.subject)
        p_uri = ns.property_uri(assertion.predicate)
        obj_node = object_to_rdf_node(assertion.object_value, assertion.object_type, ns)

        # Assertion resource metadata
        g.add((a_uri, RDF.type, ns.HGKP.KnowledgeAssertion))
        g.add((a_uri, RDF.type, PROV.Entity))
        g.add((a_uri, ns.HGKP.subject, s_uri))
        g.add((a_uri, ns.HGKP.predicate, p_uri))
        g.add((a_uri, ns.HGKP.state, ns.state_uri(assertion.state.value)))
        g.add((a_uri, ns.HGKP.domain, Literal(assertion.domain, datatype=XSD.string)))
        g.add(
            (
                a_uri,
                ns.HGKP.ontologyClass,
                ns.ontology_class_uri(assertion.domain, assertion.ontology_class),
            )
        )
        g.add(
            (
                a_uri,
                ns.HGKP.knowledgeStore,
                ns.knowledge_store_uri(assertion.knowledge_store.value),
            )
        )
        g.add(
            (
                a_uri,
                DCTERMS.created,
                Literal(assertion.created_at.isoformat(), datatype=XSD.dateTime),
            )
        )
        g.add(
            (
                a_uri,
                DCTERMS.modified,
                Literal(assertion.updated_at.isoformat(), datatype=XSD.dateTime),
            )
        )
        for tag in assertion.tags:
            g.add((a_uri, ns.HGKP.tag, Literal(tag, datatype=XSD.string)))

        # Primary content triple — the fact itself
        g.add((s_uri, p_uri, obj_node))

        # PROV-O provenance triples
        if include_provenance:
            for subj, pred, obj, graph_uri in prov_triples(assertion, ns):
                ds.graph(graph_uri).add((subj, pred, obj))
