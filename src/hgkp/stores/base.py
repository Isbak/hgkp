from typing import Protocol, runtime_checkable

from hgkp.domain.approval import ApprovalWorkflow, AuditEntry
from hgkp.domain.assertion import KnowledgeAssertion
from hgkp.domain.enums import KnowledgeState
from hgkp.stores.query import KnowledgeQuery


@runtime_checkable
class AbstractKnowledgeStore(Protocol):
    """Storage interface for the HGKP approval engine.

    All implementations must be async. Use InMemoryKnowledgeStore for tests
    and small deployments; use hgkp[sqlalchemy] for production.
    """

    async def save_assertion(self, assertion: KnowledgeAssertion) -> None: ...

    async def get_assertion(self, assertion_id: str) -> KnowledgeAssertion | None: ...

    async def list_assertions(self, query: KnowledgeQuery) -> list[KnowledgeAssertion]: ...

    async def delete_assertion(self, assertion_id: str) -> None: ...

    async def save_workflow(self, workflow: ApprovalWorkflow) -> None: ...

    async def get_workflow(self, workflow_id: str) -> ApprovalWorkflow | None: ...

    async def get_workflow_by_assertion(self, assertion_id: str) -> ApprovalWorkflow | None: ...

    async def list_workflows(
        self, state: KnowledgeState | None = None
    ) -> list[ApprovalWorkflow]: ...

    async def append_audit_entry(self, entry: AuditEntry) -> None: ...

    async def list_audit_entries(self, assertion_id: str) -> list[AuditEntry]: ...
