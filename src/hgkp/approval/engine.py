from __future__ import annotations

from hgkp.approval.audit import (
    make_assign_entry,
    make_escalate_entry,
    make_submit_entry,
    make_transition_entry,
)
from hgkp.approval.escalation import EscalationConfig
from hgkp.approval.state_machine import validate_transition
from hgkp.domain.approval import ApprovalWorkflow, AuditEntry, ReviewerAssignment
from hgkp.domain.assertion import KnowledgeAssertion
from hgkp.domain.enums import ApprovalDecision, KnowledgeState, KnowledgeStore
from hgkp.domain.provenance import Provenance
from hgkp.stores.base import AbstractKnowledgeStore
from hgkp.stores.query import KnowledgeQuery


class ApprovalEngine:
    """Orchestrates all state transitions and persists via an AbstractKnowledgeStore.

    This is the only place assertion.state should ever change.
    """

    def __init__(
        self,
        store: AbstractKnowledgeStore,
        config: EscalationConfig | None = None,
    ) -> None:
        self._store = store
        self._config = config or EscalationConfig()

    async def submit_candidate(
        self,
        subject: str,
        predicate: str,
        object_value: object,
        object_type: str,
        domain: str,
        ontology_class: str,
        knowledge_store: KnowledgeStore,
        provenance: Provenance,
        candidate_state: KnowledgeState,
    ) -> KnowledgeAssertion:
        """Create and persist a new candidate assertion."""
        if candidate_state not in (
            KnowledgeState.CANDIDATE_LLM,
            KnowledgeState.CANDIDATE_RULE,
            KnowledgeState.CANDIDATE_EXPERT,
        ):
            raise ValueError(f"candidate_state must be a CANDIDATE_* state, got {candidate_state}")

        assertion = KnowledgeAssertion(
            subject=subject,
            predicate=predicate,
            object_value=object_value,
            object_type=object_type,
            domain=domain,
            ontology_class=ontology_class,
            knowledge_store=knowledge_store,
            state=candidate_state,
            provenance=provenance,
        )
        await self._store.save_assertion(assertion)

        workflow = ApprovalWorkflow(
            assertion_id=assertion.id,
            initiated_by=provenance.creator_id,
            current_state=candidate_state,
        )
        await self._store.save_workflow(workflow)

        entry = make_submit_entry(
            workflow_id=workflow.id,
            assertion_id=assertion.id,
            actor_id=provenance.creator_id,
            initial_state=candidate_state,
        )
        await self._store.append_audit_entry(entry)

        return assertion

    async def submit_for_review(self, assertion_id: str, actor_id: str) -> ApprovalWorkflow:
        """Transition a CANDIDATE_* assertion to UNDER_REVIEW."""
        assertion, workflow = await self._load(assertion_id)
        await self._transition(assertion, workflow, KnowledgeState.UNDER_REVIEW, actor_id)
        return workflow

    async def assign_reviewer(
        self,
        assertion_id: str,
        reviewer_id: str,
        actor_id: str,
        is_senior: bool = False,
    ) -> ApprovalWorkflow:
        """Add a reviewer assignment to the workflow."""
        assertion, workflow = await self._load(assertion_id)
        assignment = ReviewerAssignment(reviewer_id=reviewer_id, is_senior=is_senior)
        workflow.reviewer_assignments.append(assignment)
        await self._store.save_workflow(workflow)

        entry = make_assign_entry(
            workflow_id=workflow.id,
            assertion_id=assertion.id,
            actor_id=actor_id,
            reviewer_id=reviewer_id,
            is_senior=is_senior,
        )
        await self._store.append_audit_entry(entry)
        return workflow

    async def approve(
        self,
        assertion_id: str,
        reviewer_id: str,
        notes: str | None = None,
    ) -> KnowledgeAssertion:
        """Approve an assertion — the human gate that promotes to trusted knowledge."""
        assertion, workflow = await self._load(assertion_id)

        updated_provenance = assertion.provenance.with_review(
            reviewer_id=reviewer_id,
            decision=ApprovalDecision.APPROVED,
            notes=notes,
        )
        assertion.provenance = updated_provenance

        await self._transition(assertion, workflow, KnowledgeState.APPROVED, reviewer_id, notes)
        workflow.decision = ApprovalDecision.APPROVED
        workflow.decided_by = reviewer_id
        workflow.notes = notes
        await self._store.save_workflow(workflow)
        return assertion

    async def reject(
        self,
        assertion_id: str,
        reviewer_id: str,
        notes: str | None = None,
    ) -> KnowledgeAssertion:
        """Reject an assertion — it remains available for expert revision."""
        assertion, workflow = await self._load(assertion_id)

        updated_provenance = assertion.provenance.with_review(
            reviewer_id=reviewer_id,
            decision=ApprovalDecision.REJECTED,
            notes=notes,
        )
        assertion.provenance = updated_provenance

        await self._transition(assertion, workflow, KnowledgeState.REJECTED, reviewer_id, notes)
        workflow.decision = ApprovalDecision.REJECTED
        workflow.decided_by = reviewer_id
        workflow.notes = notes
        await self._store.save_workflow(workflow)
        return assertion

    async def escalate(
        self,
        assertion_id: str,
        actor_id: str,
        reason: str,
    ) -> ApprovalWorkflow:
        """Escalate the workflow to the next review tier."""
        assertion, workflow = await self._load(assertion_id)
        workflow.escalation_level += 1
        workflow.escalation_reason = reason
        workflow.decision = ApprovalDecision.ESCALATED
        await self._store.save_workflow(workflow)

        entry = make_escalate_entry(
            workflow_id=workflow.id,
            assertion_id=assertion.id,
            actor_id=actor_id,
            reason=reason,
            escalation_level=workflow.escalation_level,
        )
        await self._store.append_audit_entry(entry)
        return workflow

    async def supersede(
        self,
        assertion_id: str,
        actor_id: str,
        new_assertion_id: str,
    ) -> KnowledgeAssertion:
        """Mark an approved assertion as superseded by a newer one."""
        assertion, workflow = await self._load(assertion_id)
        await self._transition(
            assertion,
            workflow,
            KnowledgeState.SUPERSEDED,
            actor_id,
            details={"superseded_by": new_assertion_id},
        )
        return assertion

    async def archive(self, assertion_id: str, actor_id: str) -> KnowledgeAssertion:
        """Move an assertion to the terminal ARCHIVED state."""
        assertion, workflow = await self._load(assertion_id)
        await self._transition(assertion, workflow, KnowledgeState.ARCHIVED, actor_id)
        return assertion

    async def get_audit_trail(self, assertion_id: str) -> list[AuditEntry]:
        return await self._store.list_audit_entries(assertion_id)

    async def list_assertions(self, query: KnowledgeQuery) -> list[KnowledgeAssertion]:
        """Query assertions with a KnowledgeQuery filter."""
        return await self._store.list_assertions(query)

    async def list_approved(self, domain: str | None = None) -> list[KnowledgeAssertion]:
        return await self._store.list_assertions(KnowledgeQuery.approved(domain=domain))

    async def list_pending_review(self, domain: str | None = None) -> list[ApprovalWorkflow]:
        return await self._store.list_workflows(state=KnowledgeState.UNDER_REVIEW)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _load(self, assertion_id: str) -> tuple[KnowledgeAssertion, ApprovalWorkflow]:
        assertion = await self._store.get_assertion(assertion_id)
        if assertion is None:
            raise ValueError(f"Assertion not found: {assertion_id}")
        workflow = await self._store.get_workflow_by_assertion(assertion_id)
        if workflow is None:
            raise ValueError(f"No workflow found for assertion: {assertion_id}")
        return assertion, workflow

    async def _transition(
        self,
        assertion: KnowledgeAssertion,
        workflow: ApprovalWorkflow,
        to_state: KnowledgeState,
        actor_id: str,
        notes: str | None = None,
        details: dict[str, str] | None = None,
    ) -> None:
        from_state = assertion.state
        validate_transition(from_state, to_state)

        assertion.state = to_state
        assertion.touch()
        workflow.current_state = to_state
        await self._store.save_assertion(assertion)
        await self._store.save_workflow(workflow)

        entry = make_transition_entry(
            workflow_id=workflow.id,
            assertion_id=assertion.id,
            actor_id=actor_id,
            from_state=from_state,
            to_state=to_state,
            details={**(details or {}), **({"notes": notes} if notes else {})},
        )
        await self._store.append_audit_entry(entry)
