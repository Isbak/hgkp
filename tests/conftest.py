import pytest

from hgkp.approval.engine import ApprovalEngine
from hgkp.approval.escalation import EscalationConfig
from hgkp.domain.enums import EvidenceType
from hgkp.domain.provenance import Provenance
from hgkp.stores.memory import InMemoryKnowledgeStore


@pytest.fixture
def store() -> InMemoryKnowledgeStore:
    return InMemoryKnowledgeStore()


@pytest.fixture
def engine(store: InMemoryKnowledgeStore) -> ApprovalEngine:
    config = EscalationConfig(trusted_expert_domains=["product"])
    return ApprovalEngine(store=store, config=config)


@pytest.fixture
def sample_provenance() -> Provenance:
    return Provenance(
        source_uri="https://example.com/doc.pdf",
        source_type=EvidenceType.DOCUMENT,
        creator_id="agent:test-agent",
        confidence_score=0.85,
        extraction_method="llm:claude-sonnet-4-6",
        evidence_references=["chunk-001"],
    )
