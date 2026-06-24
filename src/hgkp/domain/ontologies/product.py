from __future__ import annotations

from pydantic import Field

from hgkp.domain.ontologies.base import OntologyClass


class ProductEntity(OntologyClass):
    """An entity in the Product ontology."""

    domain: str = "product"
    ontology_class: str = "Product"
    product_line: str | None = None
    capabilities: list[str] = Field(default_factory=list)
    lifecycle_stage: str | None = None  # "concept", "development", "active", "deprecated"
    owner_domain: str | None = None


class ProductCapability(OntologyClass):
    domain: str = "product"
    ontology_class: str = "Product.capability"
    product_id: str | None = None
    capability_type: str | None = None  # "functional", "non-functional", "integration"
