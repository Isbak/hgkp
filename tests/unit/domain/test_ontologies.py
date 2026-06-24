"""Tests for domain ontology schemas."""

import pytest

from hgkp.domain.ontologies import (
    ApplicationEntity,
    BusinessCapabilityEntity,
    ControlEntity,
    ProcessEntity,
    ProcessStep,
    ProductCapability,
    ProductEntity,
    RiskEntity,
    TechnologyEntity,
)


def test_product_entity_defaults():
    p = ProductEntity(name="ProductX", description="A test product")
    assert p.domain == "product"
    assert p.ontology_class == "Product"
    assert p.capabilities == []
    assert len(p.id) == 26


def test_product_capability():
    cap = ProductCapability(name="real-time sync", product_id="p-001")
    assert cap.ontology_class == "Product.capability"
    assert cap.domain == "product"


def test_process_entity_defaults():
    p = ProcessEntity(name="Order Fulfillment")
    assert p.domain == "process"
    assert p.ontology_class == "Process"
    assert p.inputs == []
    assert p.outputs == []


def test_process_step():
    s = ProcessStep(name="Validate Order", step_order=1, process_id="proc-001")
    assert s.step_order == 1
    assert not s.is_automated


def test_application_entity():
    app = ApplicationEntity(name="Order Service", layer="business")
    assert app.domain == "enterprise_arch"
    assert app.ontology_class == "EA.application"


def test_business_capability_entity():
    bc = BusinessCapabilityEntity(name="Order Management", capability_level=2)
    assert bc.capability_level == 2


def test_technology_entity():
    tech = TechnologyEntity(name="PostgreSQL", vendor="PostgreSQL Global Development Group")
    assert tech.domain == "enterprise_arch"
    assert tech.ontology_class == "EA.technology"


def test_risk_entity():
    risk = RiskEntity(
        name="Data Breach",
        risk_category="operational",
        likelihood="possible",
        impact="major",
    )
    assert risk.domain == "risk"
    assert risk.ontology_class == "Risk"
    assert risk.mitigations == []


def test_control_entity():
    ctrl = ControlEntity(name="Encryption at Rest", control_type="preventive", automated=True)
    assert ctrl.automated is True
    assert ctrl.domain == "risk"


def test_ontology_class_frozen():
    from pydantic import ValidationError

    p = ProductEntity(name="Foo")
    with pytest.raises((ValidationError, TypeError)):
        p.name = "Bar"  # type: ignore[misc]


def test_ontology_class_tags():
    p = ProcessEntity(name="Deploy", tags=["devops", "release"])
    assert "devops" in p.tags


def test_ontology_parent_class():
    cap = ProductCapability(name="sync", parent_class="Product")
    assert cap.parent_class == "Product"
