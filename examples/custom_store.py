"""Example: implement a custom AbstractKnowledgeStore.

Use this as a template to integrate HGKP with any persistence backend
(Redis, DynamoDB, a custom database, etc.).
"""

from __future__ import annotations

from hgkp.domain.approval import ApprovalWorkflow, AuditEntry
from hgkp.domain.assertion import KnowledgeAssertion
from hgkp.domain.enums import KnowledgeState
from hgkp.stores.base import AbstractKnowledgeStore
from hgkp.stores.query import KnowledgeQuery


class MyCustomStore:
    """Stub showing the full AbstractKnowledgeStore interface.

    Replace each method body with your actual storage calls.
    Verify it satisfies the Protocol with isinstance(store, AbstractKnowledgeStore).
    """

    async def save_assertion(self, assertion: KnowledgeAssertion) -> None:
        # e.g., await db.execute("INSERT INTO assertions ...", assertion.model_dump())
        raise NotImplementedError

    async def get_assertion(self, assertion_id: str) -> KnowledgeAssertion | None:
        raise NotImplementedError

    async def list_assertions(self, query: KnowledgeQuery) -> list[KnowledgeAssertion]:
        raise NotImplementedError

    async def delete_assertion(self, assertion_id: str) -> None:
        raise NotImplementedError

    async def save_workflow(self, workflow: ApprovalWorkflow) -> None:
        raise NotImplementedError

    async def get_workflow(self, workflow_id: str) -> ApprovalWorkflow | None:
        raise NotImplementedError

    async def get_workflow_by_assertion(self, assertion_id: str) -> ApprovalWorkflow | None:
        raise NotImplementedError

    async def list_workflows(
        self, state: KnowledgeState | None = None
    ) -> list[ApprovalWorkflow]:
        raise NotImplementedError

    async def append_audit_entry(self, entry: AuditEntry) -> None:
        raise NotImplementedError

    async def list_audit_entries(self, assertion_id: str) -> list[AuditEntry]:
        raise NotImplementedError


# Verify the store satisfies the Protocol at runtime
store = MyCustomStore()
assert isinstance(store, AbstractKnowledgeStore), "Store does not satisfy the protocol!"
print("Custom store satisfies AbstractKnowledgeStore protocol ✓")
