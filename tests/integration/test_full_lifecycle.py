"""Integration test: full pipeline from candidate submission to approved knowledge."""

import pytest

from hgkp.approval.engine import ApprovalEngine
from hgkp.approval.escalation import EscalationConfig
from hgkp.domain.enums import EvidenceType, KnowledgeState, KnowledgeStore
from hgkp.domain.provenance import Provenance
from hgkp.mcp.tools.gaps import identify_knowledge_gaps
from hgkp.mcp.tools.query import query_approved_knowledge
from hgkp.mcp.tools.submit import submit_candidate_knowledge
from hgkp.stores.memory import InMemoryKnowledgeStore


@pytest.fixture
def engine():
    store = InMemoryKnowledgeStore()
    config = EscalationConfig(trusted_expert_domains=["product"])
    return ApprovalEngine(store=store, config=config)


@pytest.mark.asyncio
async def test_full_llm_candidate_to_approved(engine):
    """LLM agent submits → human reviews → approves → appears in approved query."""

    # 1. AI agent submits candidate knowledge
    submit_result = await submit_candidate_knowledge(
        engine=engine,
        subject="ProductX",
        predicate="has_capability",
        object_value="realtime-sync",
        object_type="string",
        domain="product",
        ontology_class="Product.capability",
        knowledge_store=KnowledgeStore.INTERNAL,
        source_uri="https://confluence.example.com/productx",
        creator_id="agent:claude",
        confidence_score=0.82,
        extraction_method="llm:claude-sonnet-4-6",
        evidence_references=["chunk-001", "chunk-002"],
    )
    assertion_id = submit_result["assertion_id"]
    assert submit_result["state"] == KnowledgeState.CANDIDATE_LLM

    # 2. Not yet visible in approved knowledge
    approved = await query_approved_knowledge(engine=engine, domain="product")
    assert approved["count"] == 0

    # 3. Submit for human review
    await engine.submit_for_review(assertion_id, actor_id="agent:claude")

    # 4. Human reviewer approves
    assertion = await engine.approve(
        assertion_id, reviewer_id="user:alice@example.com", notes="Verified against product docs"
    )
    assert assertion.state == KnowledgeState.APPROVED

    # 5. Now visible in approved knowledge
    approved = await query_approved_knowledge(engine=engine, domain="product")
    assert approved["count"] == 1
    assert approved["assertions"][0]["subject"] == "ProductX"
    assert approved["assertions"][0]["reviewed_by"] == "user:alice@example.com"


@pytest.mark.asyncio
async def test_rejected_candidate_can_be_revised(engine):
    """A rejected assertion can be resubmitted by an expert."""
    provenance = Provenance(
        source_uri="https://example.com/doc",
        source_type=EvidenceType.DOCUMENT,
        creator_id="agent:test",
        confidence_score=0.6,
        extraction_method="llm:test",
    )
    assertion = await engine.submit_candidate(
        subject="RiskA",
        predicate="likelihood",
        object_value="high",
        object_type="string",
        domain="risk",
        ontology_class="Risk",
        knowledge_store=KnowledgeStore.INTERNAL,
        provenance=provenance,
        candidate_state=KnowledgeState.CANDIDATE_LLM,
    )

    await engine.submit_for_review(assertion.id, actor_id="agent:test")
    await engine.reject(assertion.id, reviewer_id="user:bob", notes="Value is incorrect")

    reloaded = await engine._store.get_assertion(assertion.id)
    assert reloaded is not None
    assert reloaded.state == KnowledgeState.REJECTED

    # Expert revises and resubmits
    expert_provenance = Provenance(
        source_uri="expert-knowledge",
        source_type=EvidenceType.EXPERT,
        creator_id="user:expert",
        confidence_score=0.98,
        extraction_method="expert:direct",
    )
    revised = await engine.submit_candidate(
        subject="RiskA",
        predicate="likelihood",
        object_value="medium",
        object_type="string",
        domain="risk",
        ontology_class="Risk",
        knowledge_store=KnowledgeStore.INTERNAL,
        provenance=expert_provenance,
        candidate_state=KnowledgeState.CANDIDATE_EXPERT,
    )
    assert revised.state == KnowledgeState.CANDIDATE_EXPERT


@pytest.mark.asyncio
async def test_knowledge_gaps_update_after_approval(engine):
    """Gap analysis reflects what's been approved vs still missing."""
    expected = ["has_capability", "has_owner", "has_version"]

    gaps_before = await identify_knowledge_gaps(
        engine=engine,
        domain="product",
        subject="ProductX",
        expected_predicates=expected,
    )
    assert gaps_before["missing"] == 3

    # Submit and approve one assertion
    submit_result = await submit_candidate_knowledge(
        engine=engine,
        subject="ProductX",
        predicate="has_capability",
        object_value="offline-mode",
        object_type="string",
        domain="product",
        ontology_class="Product.capability",
        knowledge_store=KnowledgeStore.INTERNAL,
        source_uri="https://example.com",
        creator_id="agent:test",
        confidence_score=0.9,
        extraction_method="rule:v1",
    )
    assertion_id = submit_result["assertion_id"]
    await engine.submit_for_review(assertion_id, actor_id="agent:test")
    await engine.approve(assertion_id, reviewer_id="user:alice")

    gaps_after = await identify_knowledge_gaps(
        engine=engine,
        domain="product",
        subject="ProductX",
        expected_predicates=expected,
    )
    assert gaps_after["missing"] == 2
    approved_gap = next(g for g in gaps_after["gaps"] if g["predicate"] == "has_capability")
    assert approved_gap["status"] == "approved"


@pytest.mark.asyncio
async def test_audit_trail_completeness(engine):
    """Every action in the lifecycle must be recorded in the audit trail."""
    provenance = Provenance(
        source_uri="https://example.com",
        source_type=EvidenceType.SYSTEM,
        creator_id="agent:test",
        confidence_score=0.8,
        extraction_method="llm:test",
    )
    assertion = await engine.submit_candidate(
        subject="S",
        predicate="p",
        object_value="v",
        object_type="string",
        domain="d",
        ontology_class="D.class",
        knowledge_store=KnowledgeStore.PUBLIC,
        provenance=provenance,
        candidate_state=KnowledgeState.CANDIDATE_LLM,
    )
    await engine.submit_for_review(assertion.id, actor_id="agent:test")
    await engine.approve(assertion.id, reviewer_id="user:alice")

    trail = await engine.get_audit_trail(assertion.id)
    assert len(trail) >= 3  # SUBMIT + TRANSITION(→UNDER_REVIEW) + TRANSITION(→APPROVED)
    actions = {e.action.value for e in trail}
    assert "SUBMIT" in actions
    assert "TRANSITION" in actions
