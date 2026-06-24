from typing import Any

from hgkp.domain.approval import AuditEntry
from hgkp.domain.enums import AuditAction, KnowledgeState


def make_transition_entry(
    workflow_id: str,
    assertion_id: str,
    actor_id: str,
    from_state: KnowledgeState,
    to_state: KnowledgeState,
    details: dict[str, Any] | None = None,
) -> AuditEntry:
    return AuditEntry(
        workflow_id=workflow_id,
        assertion_id=assertion_id,
        actor_id=actor_id,
        action=AuditAction.TRANSITION,
        from_state=from_state,
        to_state=to_state,
        details=details or {},
    )


def make_submit_entry(
    workflow_id: str,
    assertion_id: str,
    actor_id: str,
    initial_state: KnowledgeState,
) -> AuditEntry:
    return AuditEntry(
        workflow_id=workflow_id,
        assertion_id=assertion_id,
        actor_id=actor_id,
        action=AuditAction.SUBMIT,
        from_state=None,
        to_state=initial_state,
    )


def make_escalate_entry(
    workflow_id: str,
    assertion_id: str,
    actor_id: str,
    reason: str,
    escalation_level: int,
) -> AuditEntry:
    return AuditEntry(
        workflow_id=workflow_id,
        assertion_id=assertion_id,
        actor_id=actor_id,
        action=AuditAction.ESCALATE,
        details={"reason": reason, "escalation_level": escalation_level},
    )


def make_assign_entry(
    workflow_id: str,
    assertion_id: str,
    actor_id: str,
    reviewer_id: str,
    is_senior: bool = False,
) -> AuditEntry:
    return AuditEntry(
        workflow_id=workflow_id,
        assertion_id=assertion_id,
        actor_id=actor_id,
        action=AuditAction.ASSIGN_REVIEWER,
        details={"reviewer_id": reviewer_id, "is_senior": is_senior},
    )
