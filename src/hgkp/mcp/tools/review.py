from __future__ import annotations

from typing import Any

from hgkp.approval.engine import ApprovalEngine


async def list_pending_review(
    engine: ApprovalEngine,
    domain: str | None = None,
) -> dict[str, Any]:
    """List assertions awaiting human review.

    Human reviewers use this to see what needs their attention.
    """
    workflows = await engine.list_pending_review(domain=domain)

    items = []
    for wf in workflows:
        assertion = await engine._store.get_assertion(wf.assertion_id)
        if assertion is None:
            continue
        items.append(
            {
                "workflow_id": wf.id,
                "assertion_id": wf.assertion_id,
                "subject": assertion.subject,
                "predicate": assertion.predicate,
                "object_value": assertion.object_value,
                "domain": assertion.domain,
                "confidence_score": assertion.provenance.confidence_score,
                "extraction_method": assertion.provenance.extraction_method,
                "initiated_by": wf.initiated_by,
                "escalation_level": wf.escalation_level,
                "reviewer_ids": wf.active_reviewer_ids,
            }
        )

    return {"count": len(items), "pending": items}


async def get_workflow_status(
    engine: ApprovalEngine,
    assertion_id: str,
) -> dict[str, Any]:
    """Get the approval workflow status for a specific assertion."""
    workflow = await engine._store.get_workflow_by_assertion(assertion_id)
    if workflow is None:
        return {"error": f"No workflow found for assertion: {assertion_id}"}

    audit_entries = await engine.get_audit_trail(assertion_id)

    return {
        "workflow_id": workflow.id,
        "assertion_id": workflow.assertion_id,
        "current_state": workflow.current_state,
        "is_open": workflow.is_open,
        "initiated_by": workflow.initiated_by,
        "initiated_at": workflow.initiated_at.isoformat(),
        "escalation_level": workflow.escalation_level,
        "escalation_reason": workflow.escalation_reason,
        "decision": workflow.decision,
        "decided_by": workflow.decided_by,
        "notes": workflow.notes,
        "reviewer_assignments": [
            {
                "reviewer_id": a.reviewer_id,
                "is_senior": a.is_senior,
                "accepted": a.accepted,
            }
            for a in workflow.reviewer_assignments
        ],
        "audit_trail": [
            {
                "action": e.action,
                "from_state": e.from_state,
                "to_state": e.to_state,
                "actor_id": e.actor_id,
                "timestamp": e.timestamp.isoformat(),
            }
            for e in audit_entries
        ],
    }
