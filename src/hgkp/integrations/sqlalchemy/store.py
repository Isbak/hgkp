from __future__ import annotations

import json

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from hgkp.domain.approval import ApprovalWorkflow, AuditEntry, ReviewerAssignment
from hgkp.domain.assertion import KnowledgeAssertion
from hgkp.domain.enums import ApprovalDecision, AuditAction, KnowledgeState, KnowledgeStore
from hgkp.domain.provenance import Provenance
from hgkp.integrations.sqlalchemy.models import AssertionRow, AuditEntryRow, WorkflowRow
from hgkp.stores.query import KnowledgeQuery


class SQLAlchemyKnowledgeStore:
    """Persistent knowledge store backed by any SQLAlchemy-supported database.

    Usage::

        engine = create_async_engine("postgresql+asyncpg://...", echo=False)
        factory = async_sessionmaker(engine, expire_on_commit=False)
        store = SQLAlchemyKnowledgeStore(session_factory=factory)
    """

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    # ------------------------------------------------------------------
    # Assertions
    # ------------------------------------------------------------------

    async def save_assertion(self, assertion: KnowledgeAssertion) -> None:
        async with self._session_factory() as session, session.begin():
            row = self._to_assertion_row(assertion)
            await session.merge(row)

    async def get_assertion(self, assertion_id: str) -> KnowledgeAssertion | None:
        async with self._session_factory() as session:
            row = await session.get(AssertionRow, assertion_id)
            return self._from_assertion_row(row) if row is not None else None

    async def list_assertions(self, query: KnowledgeQuery) -> list[KnowledgeAssertion]:
        async with self._session_factory() as session:
            stmt = select(AssertionRow)
            if query.domain is not None:
                stmt = stmt.where(AssertionRow.domain == query.domain)
            if query.subject is not None:
                stmt = stmt.where(AssertionRow.subject == query.subject)
            if query.predicate is not None:
                stmt = stmt.where(AssertionRow.predicate == query.predicate)
            if query.states:
                stmt = stmt.where(AssertionRow.state.in_([s.value for s in query.states]))
            if query.knowledge_store is not None:
                stmt = stmt.where(AssertionRow.knowledge_store == query.knowledge_store.value)
            stmt = stmt.offset(query.offset).limit(query.limit)

            rows = list((await session.execute(stmt)).scalars().all())
            results = [self._from_assertion_row(r) for r in rows]

            # Tags filtering done in Python — JSON containment is dialect-specific
            if query.tags:
                results = [a for a in results if any(t in a.tags for t in query.tags)]

            return results

    async def delete_assertion(self, assertion_id: str) -> None:
        async with self._session_factory() as session, session.begin():
            await session.execute(
                delete(AssertionRow).where(AssertionRow.id == assertion_id)
            )

    # ------------------------------------------------------------------
    # Workflows
    # ------------------------------------------------------------------

    async def save_workflow(self, workflow: ApprovalWorkflow) -> None:
        async with self._session_factory() as session, session.begin():
            row = self._to_workflow_row(workflow)
            await session.merge(row)

    async def get_workflow(self, workflow_id: str) -> ApprovalWorkflow | None:
        async with self._session_factory() as session:
            row = await session.get(WorkflowRow, workflow_id)
            return self._from_workflow_row(row) if row is not None else None

    async def get_workflow_by_assertion(self, assertion_id: str) -> ApprovalWorkflow | None:
        async with self._session_factory() as session:
            stmt = select(WorkflowRow).where(WorkflowRow.assertion_id == assertion_id)
            row = (await session.execute(stmt)).scalars().first()
            return self._from_workflow_row(row) if row is not None else None

    async def list_workflows(
        self, state: KnowledgeState | None = None
    ) -> list[ApprovalWorkflow]:
        async with self._session_factory() as session:
            stmt = select(WorkflowRow)
            if state is not None:
                stmt = stmt.where(WorkflowRow.current_state == state.value)
            rows = list((await session.execute(stmt)).scalars().all())
            return [self._from_workflow_row(r) for r in rows]

    # ------------------------------------------------------------------
    # Audit entries (append-only)
    # ------------------------------------------------------------------

    async def append_audit_entry(self, entry: AuditEntry) -> None:
        async with self._session_factory() as session, session.begin():
            # session.add() guarantees INSERT — never use merge() here
            session.add(self._to_audit_row(entry))

    async def list_audit_entries(self, assertion_id: str) -> list[AuditEntry]:
        async with self._session_factory() as session:
            stmt = (
                select(AuditEntryRow)
                .where(AuditEntryRow.assertion_id == assertion_id)
                .order_by(AuditEntryRow.timestamp)
            )
            rows = list((await session.execute(stmt)).scalars().all())
            return [self._from_audit_row(r) for r in rows]

    # ------------------------------------------------------------------
    # Marshal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _to_assertion_row(a: KnowledgeAssertion) -> AssertionRow:
        return AssertionRow(
            id=a.id,
            subject=a.subject,
            predicate=a.predicate,
            object_value=json.dumps(a.object_value),
            object_type=a.object_type,
            domain=a.domain,
            ontology_class=a.ontology_class,
            knowledge_store=a.knowledge_store.value,
            state=a.state.value,
            provenance=a.provenance.model_dump(mode="json"),
            tags=a.tags,
            embedding_vector=a.embedding_vector,
            created_at=a.created_at,
            updated_at=a.updated_at,
        )

    @staticmethod
    def _from_assertion_row(r: AssertionRow) -> KnowledgeAssertion:
        return KnowledgeAssertion(
            id=r.id,
            subject=r.subject,
            predicate=r.predicate,
            object_value=json.loads(r.object_value),
            object_type=r.object_type,
            domain=r.domain,
            ontology_class=r.ontology_class,
            knowledge_store=KnowledgeStore(r.knowledge_store),
            state=KnowledgeState(r.state),
            provenance=Provenance.model_validate(r.provenance),
            tags=list(r.tags),
            embedding_vector=list(r.embedding_vector) if r.embedding_vector is not None else None,
            created_at=r.created_at,
            updated_at=r.updated_at,
        )

    @staticmethod
    def _to_workflow_row(w: ApprovalWorkflow) -> WorkflowRow:
        return WorkflowRow(
            id=w.id,
            assertion_id=w.assertion_id,
            initiated_by=w.initiated_by,
            initiated_at=w.initiated_at,
            current_state=w.current_state.value,
            reviewer_assignments=[ra.model_dump(mode="json") for ra in w.reviewer_assignments],
            escalation_level=w.escalation_level,
            escalation_reason=w.escalation_reason,
            decision=w.decision.value if w.decision is not None else None,
            decided_at=w.decided_at,
            decided_by=w.decided_by,
            notes=w.notes,
        )

    @staticmethod
    def _from_workflow_row(r: WorkflowRow) -> ApprovalWorkflow:
        return ApprovalWorkflow(
            id=r.id,
            assertion_id=r.assertion_id,
            initiated_by=r.initiated_by,
            initiated_at=r.initiated_at,
            current_state=KnowledgeState(r.current_state),
            reviewer_assignments=[
                ReviewerAssignment.model_validate(a) for a in r.reviewer_assignments
            ],
            escalation_level=r.escalation_level,
            escalation_reason=r.escalation_reason,
            decision=ApprovalDecision(r.decision) if r.decision is not None else None,
            decided_at=r.decided_at,
            decided_by=r.decided_by,
            notes=r.notes,
        )

    @staticmethod
    def _to_audit_row(e: AuditEntry) -> AuditEntryRow:
        return AuditEntryRow(
            id=e.id,
            workflow_id=e.workflow_id,
            assertion_id=e.assertion_id,
            actor_id=e.actor_id,
            action=e.action.value,
            from_state=e.from_state.value if e.from_state is not None else None,
            to_state=e.to_state.value if e.to_state is not None else None,
            timestamp=e.timestamp,
            details=dict(e.details),
        )

    @staticmethod
    def _from_audit_row(r: AuditEntryRow) -> AuditEntry:
        return AuditEntry(
            id=r.id,
            workflow_id=r.workflow_id,
            assertion_id=r.assertion_id,
            actor_id=r.actor_id,
            action=AuditAction(r.action),
            from_state=KnowledgeState(r.from_state) if r.from_state is not None else None,
            to_state=KnowledgeState(r.to_state) if r.to_state is not None else None,
            timestamp=r.timestamp,
            details=dict(r.details),
        )
