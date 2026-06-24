from hgkp.domain.approval import ApprovalWorkflow, AuditEntry
from hgkp.domain.assertion import KnowledgeAssertion
from hgkp.domain.enums import KnowledgeState
from hgkp.stores.query import KnowledgeQuery


class InMemoryKnowledgeStore:
    """Thread-safe in-memory store for testing and small deployments.

    Not suitable for production — data is lost on process restart.
    """

    def __init__(self) -> None:
        self._assertions: dict[str, KnowledgeAssertion] = {}
        self._workflows: dict[str, ApprovalWorkflow] = {}
        self._assertion_to_workflow: dict[str, str] = {}
        self._audit_entries: dict[str, list[AuditEntry]] = {}

    async def save_assertion(self, assertion: KnowledgeAssertion) -> None:
        self._assertions[assertion.id] = assertion

    async def get_assertion(self, assertion_id: str) -> KnowledgeAssertion | None:
        return self._assertions.get(assertion_id)

    async def list_assertions(self, query: KnowledgeQuery) -> list[KnowledgeAssertion]:
        results = list(self._assertions.values())

        if query.domain is not None:
            results = [a for a in results if a.domain == query.domain]
        if query.subject is not None:
            results = [a for a in results if a.subject == query.subject]
        if query.predicate is not None:
            results = [a for a in results if a.predicate == query.predicate]
        if query.states:
            results = [a for a in results if a.state in query.states]
        if query.knowledge_store is not None:
            results = [a for a in results if a.knowledge_store == query.knowledge_store]
        if query.tags:
            results = [a for a in results if any(t in a.tags for t in query.tags)]

        return results[query.offset : query.offset + query.limit]

    async def delete_assertion(self, assertion_id: str) -> None:
        self._assertions.pop(assertion_id, None)

    async def save_workflow(self, workflow: ApprovalWorkflow) -> None:
        self._workflows[workflow.id] = workflow
        self._assertion_to_workflow[workflow.assertion_id] = workflow.id

    async def get_workflow(self, workflow_id: str) -> ApprovalWorkflow | None:
        return self._workflows.get(workflow_id)

    async def get_workflow_by_assertion(self, assertion_id: str) -> ApprovalWorkflow | None:
        workflow_id = self._assertion_to_workflow.get(assertion_id)
        if workflow_id is None:
            return None
        return self._workflows.get(workflow_id)

    async def list_workflows(self, state: KnowledgeState | None = None) -> list[ApprovalWorkflow]:
        workflows = list(self._workflows.values())
        if state is not None:
            workflows = [w for w in workflows if w.current_state == state]
        return workflows

    async def append_audit_entry(self, entry: AuditEntry) -> None:
        if entry.assertion_id not in self._audit_entries:
            self._audit_entries[entry.assertion_id] = []
        self._audit_entries[entry.assertion_id].append(entry)

    async def list_audit_entries(self, assertion_id: str) -> list[AuditEntry]:
        return list(self._audit_entries.get(assertion_id, []))

    def clear(self) -> None:
        """Reset all state — useful between test cases."""
        self._assertions.clear()
        self._workflows.clear()
        self._assertion_to_workflow.clear()
        self._audit_entries.clear()
