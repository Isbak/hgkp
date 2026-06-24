from __future__ import annotations

from pydantic import Field

from hgkp.domain.ontologies.base import OntologyClass


class ProcessEntity(OntologyClass):
    domain: str = "process"
    ontology_class: str = "Process"
    process_type: str | None = None  # "operational", "management", "support"
    owner_role: str | None = None
    inputs: list[str] = Field(default_factory=list)
    outputs: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)


class ProcessStep(OntologyClass):
    domain: str = "process"
    ontology_class: str = "Process.step"
    process_id: str | None = None
    step_order: int | None = None
    responsible_role: str | None = None
    is_automated: bool = False
