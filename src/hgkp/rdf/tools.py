from __future__ import annotations

from typing import Any

from hgkp.approval.engine import ApprovalEngine
from hgkp.domain.enums import KnowledgeState
from hgkp.rdf.builder import AssertionGraphBuilder
from hgkp.rdf.namespaces import HGKPNamespaceConfig
from hgkp.stores.query import KnowledgeQuery

_SUPPORTED_FORMATS = frozenset({"turtle", "trig", "n-triples", "n-quads", "json-ld", "n3"})

# rdflib uses different internal names for some formats
_RDFLIB_FORMAT_MAP: dict[str, str] = {
    "n-triples": "nt",
    "n-quads": "nquads",
}


async def export_as_knowledge_graph(
    engine: ApprovalEngine,
    domain: str | None = None,
    state_filter: str = "APPROVED",
    rdf_format: str = "turtle",
    include_provenance: bool = True,
    base_uri: str = "https://hgkp.io/",
    limit: int = 500,
) -> dict[str, Any]:
    """Export HGKP assertions as a serialized RDF graph.

    Args:
        engine: The ApprovalEngine whose store to query.
        domain: Restrict export to a single domain (None = all domains).
        state_filter: Comma-separated KnowledgeState names to include.
            Defaults to ``"APPROVED"`` so only trusted knowledge is exported.
        rdf_format: Serialization format passed to rdflib — one of
            ``"turtle"``, ``"trig"``, ``"n-triples"``, ``"n-quads"``,
            ``"json-ld"``, ``"n3"``.
        include_provenance: When True, PROV-O provenance triples are included.
        base_uri: Base URI for all HGKP namespaces. Override to mint URIs
            under your own domain.
        limit: Maximum number of assertions to include per call.

    Returns:
        A dict with keys ``format``, ``assertion_count``, ``triple_count``,
        ``graph_uris``, and ``data`` (the serialized RDF string).

    Raises:
        ValueError: For unknown state names or unsupported formats.
    """
    if rdf_format not in _SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported format {rdf_format!r}. Choose from: {sorted(_SUPPORTED_FORMATS)}"
        )

    states: list[KnowledgeState] = []
    for name in (s.strip() for s in state_filter.split(",")):
        try:
            states.append(KnowledgeState[name])
        except KeyError:
            valid = [s.value for s in KnowledgeState]
            raise ValueError(f"Unknown state {name!r}. Valid states: {valid}") from None

    query = KnowledgeQuery(domain=domain, states=states, limit=limit)
    assertions = await engine.list_assertions(query)

    config = HGKPNamespaceConfig(base_uri=base_uri)
    builder = AssertionGraphBuilder(config=config)
    cg = builder.build(assertions, include_provenance=include_provenance)

    meta_uri = str(builder.ns.meta_graph_uri())
    default_uri = "urn:x-rdflib:default"
    graph_uris = [
        str(g.identifier)
        for g in cg.graphs()
        if str(g.identifier) not in (meta_uri, default_uri) and len(g) > 0
    ]

    rdflib_format = _RDFLIB_FORMAT_MAP.get(rdf_format, rdf_format)
    data = cg.serialize(format=rdflib_format)
    triple_count = sum(len(g) for g in cg.graphs())

    return {
        "format": rdf_format,
        "assertion_count": len(assertions),
        "triple_count": triple_count,
        "graph_uris": graph_uris,
        "data": data,
    }
