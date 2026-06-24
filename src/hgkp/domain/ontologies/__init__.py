from hgkp.domain.ontologies.base import OntologyClass
from hgkp.domain.ontologies.enterprise_arch import (
    ApplicationEntity,
    BusinessCapabilityEntity,
    TechnologyEntity,
)
from hgkp.domain.ontologies.process import ProcessEntity, ProcessStep
from hgkp.domain.ontologies.product import ProductCapability, ProductEntity
from hgkp.domain.ontologies.risk import ControlEntity, RiskEntity

__all__ = [
    "ApplicationEntity",
    "BusinessCapabilityEntity",
    "ControlEntity",
    "OntologyClass",
    "ProcessEntity",
    "ProcessStep",
    "ProductCapability",
    "ProductEntity",
    "RiskEntity",
    "TechnologyEntity",
]
