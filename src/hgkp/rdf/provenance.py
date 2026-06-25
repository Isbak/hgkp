from __future__ import annotations

from rdflib import Literal, URIRef
from rdflib.namespace import PROV, RDF, XSD

from hgkp.domain.assertion import KnowledgeAssertion
from hgkp.rdf.namespaces import HGKPNamespaces

# quad: (subject, predicate, object, named-graph)
_Quad = tuple[URIRef, URIRef, URIRef | Literal, URIRef]


def prov_triples(assertion: KnowledgeAssertion, ns: HGKPNamespaces) -> list[_Quad]:
    """Return PROV-O quads for an assertion's provenance record.

    Each quad is (subject, predicate, object, named_graph_uri) so callers
    can add them to the correct context in a ConjunctiveGraph.
    """
    p = assertion.provenance
    a_uri = ns.assertion_uri(assertion.id)
    prov_uri = ns.provenance_uri(assertion.id)
    g_uri = ns.graph_uri(assertion.domain)

    quads: list[_Quad] = [
        # Provenance activity type declarations
        (prov_uri, RDF.type, PROV.Activity, g_uri),
        (prov_uri, RDF.type, ns.HGKP.ProvenanceRecord, g_uri),
        # Provenance metadata
        (prov_uri, ns.HGKP.sourceType, ns.evidence_type_uri(p.source_type.value), g_uri),
        (
            prov_uri,
            ns.HGKP.extractionMethod,
            Literal(p.extraction_method, datatype=XSD.string),
            g_uri,
        ),
        (
            prov_uri,
            ns.HGKP.confidenceScore,
            Literal(p.confidence_score, datatype=XSD.double),
            g_uri,
        ),
        (
            prov_uri,
            PROV.startedAtTime,
            Literal(p.created_at.isoformat(), datatype=XSD.dateTime),
            g_uri,
        ),
        # PROV-O attribution on the assertion resource
        (a_uri, PROV.wasGeneratedBy, prov_uri, g_uri),
        (a_uri, PROV.wasAttributedTo, ns.actor_uri(p.creator_id), g_uri),
        (prov_uri, PROV.wasAssociatedWith, ns.actor_uri(p.creator_id), g_uri),
    ]

    # source_uri — emit as URI reference (source_uri is required to be a string but may be
    # a non-URI key like "expert-knowledge"; fall back to xsd:anyURI literal in that case)
    source_uri_str = p.source_uri
    if source_uri_str.startswith(("http://", "https://", "urn:")):
        quads.append((prov_uri, ns.HGKP.sourceUri, URIRef(source_uri_str), g_uri))
    else:
        quads.append(
            (
                prov_uri,
                ns.HGKP.sourceUri,
                Literal(source_uri_str, datatype=XSD.string),
                g_uri,
            )
        )

    # Evidence reference chunks — one prov:wasDerivedFrom triple per reference
    for ref in p.evidence_references:
        evidence_uri = URIRef(ns.config.base_uri + "evidence/" + ref)
        quads.append((a_uri, PROV.wasDerivedFrom, evidence_uri, g_uri))

    # Review provenance — only present when assertion has been reviewed
    if p.reviewer_id is not None:
        quads.append((prov_uri, ns.HGKP.reviewedBy, ns.actor_uri(p.reviewer_id), g_uri))
        quads.append((a_uri, PROV.wasAttributedTo, ns.actor_uri(p.reviewer_id), g_uri))

        if p.review_decision is not None:
            quads.append(
                (
                    prov_uri,
                    ns.HGKP.reviewDecision,
                    ns.approval_decision_uri(p.review_decision.value),
                    g_uri,
                )
            )

        if p.reviewed_at is not None:
            quads.append(
                (
                    prov_uri,
                    PROV.endedAtTime,
                    Literal(p.reviewed_at.isoformat(), datatype=XSD.dateTime),
                    g_uri,
                )
            )

    # Supersession chain — present when this assertion revises an earlier one
    if p.parent_assertion_id is not None:
        quads.append((a_uri, PROV.wasRevisionOf, ns.assertion_uri(p.parent_assertion_id), g_uri))

    return quads
