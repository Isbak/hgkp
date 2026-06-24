from __future__ import annotations

from pydantic import Field

from hgkp.domain.ontologies.base import OntologyClass


class RiskEntity(OntologyClass):
    domain: str = "risk"
    ontology_class: str = "Risk"
    risk_category: str | None = None  # "operational", "strategic", "compliance", "financial"
    likelihood: str | None = None  # "rare", "unlikely", "possible", "likely", "almost_certain"
    impact: str | None = None  # "negligible", "minor", "moderate", "major", "catastrophic"
    owner_id: str | None = None
    mitigations: list[str] = Field(default_factory=list)
    related_controls: list[str] = Field(default_factory=list)


class ControlEntity(OntologyClass):
    domain: str = "risk"
    ontology_class: str = "Risk.control"
    control_type: str | None = None  # "preventive", "detective", "corrective"
    effectiveness: str | None = None  # "high", "medium", "low"
    automated: bool = False
    risk_ids: list[str] = Field(default_factory=list)
