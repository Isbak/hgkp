import pytest

from hgkp.approval.engine import ApprovalEngine
from hgkp.domain.enums import KnowledgeState, KnowledgeStore
from hgkp.domain.provenance import Provenance


async def _submit(engine: ApprovalEngine, provenance: Provenance):
    return await engine.submit_candidate(
        subject="ProductX",
        predicate="has_capability",
        object_value="realtime-sync",
        object_type="string",
        domain="product",
        ontology_class="Product.capability",
        knowledge_store=KnowledgeStore.INTERNAL,
        provenance=provenance,
        candidate_state=KnowledgeState.CANDIDATE_LLM,
    )


@pytest.mark.asyncio
async def test_submit_candidate_creates_assertion(engine, sample_provenance):
    assertion = await _submit(engine, sample_provenance)
    assert assertion.state == KnowledgeState.CANDIDATE_LLM

    stored = await engine._store.get_assertion(assertion.id)
    assert stored is not None
    assert stored.id == assertion.id


@pytest.mark.asyncio
async def test_submit_for_review(engine, sample_provenance):
    assertion = await _submit(engine, sample_provenance)
    workflow = await engine.submit_for_review(assertion.id, actor_id="agent:test")
    assert workflow.current_state == KnowledgeState.UNDER_REVIEW

    updated = await engine._store.get_assertion(assertion.id)
    assert updated is not None
    assert updated.state == KnowledgeState.UNDER_REVIEW


@pytest.mark.asyncio
async def test_approve_promotes_to_trusted(engine, sample_provenance):
    assertion = await _submit(engine, sample_provenance)
    await engine.submit_for_review(assertion.id, actor_id="agent:test")
    approved = await engine.approve(assertion.id, reviewer_id="user:alice", notes="LGTM")

    assert approved.state == KnowledgeState.APPROVED
    assert approved.provenance.reviewer_id == "user:alice"


@pytest.mark.asyncio
async def test_reject_moves_to_rejected(engine, sample_provenance):
    assertion = await _submit(engine, sample_provenance)
    await engine.submit_for_review(assertion.id, actor_id="agent:test")
    rejected = await engine.reject(assertion.id, reviewer_id="user:alice", notes="Not accurate")

    assert rejected.state == KnowledgeState.REJECTED


@pytest.mark.asyncio
async def test_invalid_state_transition_raises(engine, sample_provenance):
    assertion = await _submit(engine, sample_provenance)
    with pytest.raises(ValueError, match="Invalid transition"):
        await engine.approve(assertion.id, reviewer_id="user:alice")


@pytest.mark.asyncio
async def test_audit_trail_records_transitions(engine, sample_provenance):
    assertion = await _submit(engine, sample_provenance)
    await engine.submit_for_review(assertion.id, actor_id="agent:test")
    await engine.approve(assertion.id, reviewer_id="user:alice")

    trail = await engine.get_audit_trail(assertion.id)
    actions = [e.action for e in trail]
    assert "SUBMIT" in [a.value for a in actions]
    assert "TRANSITION" in [a.value for a in actions]


@pytest.mark.asyncio
async def test_list_approved(engine, sample_provenance):
    a1 = await _submit(engine, sample_provenance)
    await _submit(engine, sample_provenance)  # second candidate, not approved

    await engine.submit_for_review(a1.id, actor_id="agent:test")
    await engine.approve(a1.id, reviewer_id="user:alice")

    approved = await engine.list_approved()
    assert len(approved) == 1
    assert approved[0].id == a1.id


@pytest.mark.asyncio
async def test_nonexistent_assertion_raises(engine):
    with pytest.raises(ValueError, match="not found"):
        await engine.submit_for_review("nonexistent-id", actor_id="agent:test")
