from __future__ import annotations

from pydantic import Field

from hgkp.domain.ontologies.base import OntologyClass


class ApplicationEntity(OntologyClass):
    domain: str = "enterprise_arch"
    ontology_class: str = "EA.application"
    layer: str | None = None  # "presentation", "business", "data", "integration"
    technology_stack: list[str] = Field(default_factory=list)
    hosting: str | None = None  # "cloud", "on-premise", "hybrid"
    owner_team: str | None = None


class BusinessCapabilityEntity(OntologyClass):
    domain: str = "enterprise_arch"
    ontology_class: str = "EA.business_capability"
    capability_level: int | None = None  # 1=strategic, 2=operational, 3=tactical
    supporting_applications: list[str] = Field(default_factory=list)


class TechnologyEntity(OntologyClass):
    domain: str = "enterprise_arch"
    ontology_class: str = "EA.technology"
    technology_type: str | None = None  # "platform", "tool", "language", "framework"
    lifecycle_status: str | None = None  # "emerging", "current", "retiring", "retired"
    vendor: str | None = None
