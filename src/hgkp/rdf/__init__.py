try:
    import rdflib  # noqa: F401

    from hgkp.rdf.builder import AssertionGraphBuilder
    from hgkp.rdf.namespaces import HGKPNamespaceConfig, HGKPNamespaces

    __all__ = ["AssertionGraphBuilder", "HGKPNamespaceConfig", "HGKPNamespaces"]
except ImportError as exc:
    raise ImportError(
        "rdflib is required for RDF export. Install with: pip install hgkp[rdf]"
    ) from exc
