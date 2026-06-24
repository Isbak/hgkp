import pytest

from hgkp.approval.audit import (
    make_assign_entry,
    make_escalate_entry,
    make_submit_entry,
    make_transition_entry,
)
from hgkp.domain.enums import AuditAction, KnowledgeState


def test_transition_entry_fields():
    entry = make_transition_entry(
        workflow_id="wf-1",
        assertion_id="a-1",
        actor_id="user:alice",
        from_state=KnowledgeState.CANDIDATE_LLM,
        to_state=KnowledgeState.UNDER_REVIEW,
    )
    assert entry.action == AuditAction.TRANSITION
    assert entry.from_state == KnowledgeState.CANDIDATE_LLM
    assert entry.to_state == KnowledgeState.UNDER_REVIEW
    assert entry.actor_id == "user:alice"


def test_submit_entry_has_no_from_state():
    entry = make_submit_entry(
        workflow_id="wf-1",
        assertion_id="a-1",
        actor_id="agent:test",
        initial_state=KnowledgeState.CANDIDATE_LLM,
    )
    assert entry.action == AuditAction.SUBMIT
    assert entry.from_state is None
    assert entry.to_state == KnowledgeState.CANDIDATE_LLM


def test_escalate_entry_fields():
    entry = make_escalate_entry(
        workflow_id="wf-1",
        assertion_id="a-1",
        actor_id="user:alice",
        reason="Confidence too low",
        escalation_level=1,
    )
    assert entry.action == AuditAction.ESCALATE
    assert entry.details["escalation_level"] == 1
    assert "Confidence" in entry.details["reason"]


def test_assign_entry_records_reviewer():
    entry = make_assign_entry(
        workflow_id="wf-1",
        assertion_id="a-1",
        actor_id="user:alice",
        reviewer_id="user:bob",
        is_senior=True,
    )
    assert entry.action == AuditAction.ASSIGN_REVIEWER
    assert entry.details["reviewer_id"] == "user:bob"
    assert entry.details["is_senior"] is True


def test_audit_entries_are_frozen():
    from pydantic import ValidationError

    entry = make_transition_entry(
        workflow_id="wf-1",
        assertion_id="a-1",
        actor_id="user:alice",
        from_state=KnowledgeState.MISSING,
        to_state=KnowledgeState.CANDIDATE_LLM,
    )
    with pytest.raises((ValidationError, TypeError)):
        entry.actor_id = "someone-else"  # type: ignore[misc]
