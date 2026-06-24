# Domain Ontologies

Ontology classes define the schema for entities in each domain. They extend `OntologyClass` (a frozen Pydantic model).

## Product Ontology (`domain="product"`)

| Class | ontology_class | Key fields |
|---|---|---|
| `ProductEntity` | `Product` | product_line, capabilities, lifecycle_stage |
| `ProductCapability` | `Product.capability` | product_id, capability_type |

## Process Ontology (`domain="process"`)

| Class | ontology_class | Key fields |
|---|---|---|
| `ProcessEntity` | `Process` | process_type, owner_role, inputs, outputs |
| `ProcessStep` | `Process.step` | process_id, step_order, is_automated |

## Enterprise Architecture Ontology (`domain="enterprise_arch"`)

| Class | ontology_class | Key fields |
|---|---|---|
| `ApplicationEntity` | `EA.application` | layer, technology_stack, hosting |
| `BusinessCapabilityEntity` | `EA.business_capability` | capability_level, supporting_applications |
| `TechnologyEntity` | `EA.technology` | technology_type, lifecycle_status, vendor |

## Risk Ontology (`domain="risk"`)

| Class | ontology_class | Key fields |
|---|---|---|
| `RiskEntity` | `Risk` | risk_category, likelihood, impact, mitigations |
| `ControlEntity` | `Risk.control` | control_type, effectiveness, automated |

## Adding a New Ontology Domain

1. Create `src/hgkp/domain/ontologies/my_domain.py`
2. Extend `OntologyClass` and set `domain` and `ontology_class` defaults
3. Export from `src/hgkp/domain/ontologies/__init__.py`
4. Write unit tests in `tests/unit/domain/`
5. Update this file with the new domain table
