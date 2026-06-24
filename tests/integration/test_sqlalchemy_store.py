"""Integration tests for SQLAlchemyKnowledgeStore using in-memory SQLite."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from hgkp.approval.engine import ApprovalEngine
from hgkp.approval.escalation import EscalationConfig
from hgkp.domain.approval import ApprovalWorkflow, AuditEntry, ReviewerAssignment
from hgkp.domain.assertion import KnowledgeAssertion
from hgkp.domain.enums import (
    ApprovalDecision,
    AuditAction,
    EvidenceType,
    KnowledgeState,
    KnowledgeStore,
    utcnow,
)
from hgkp.domain.provenance import Provenance
from hgkp.integrations.sqlalchemy.models import Base
from hgkp.integrations.sqlalchemy.store import SQLAlchemyKnowledgeStore
from hgkp.stores.base import AbstractKnowledgeStore
from hgkp.stores.query import KnowledgeQuery


@pytest.fixture
async def sqlalchemy_store() -> AsyncGenerator[SQLAlchemyKnowledgeStore, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
        engine, expire_on_commit=False
    )
    yield SQLAlchemyKnowledgeStore(session_factory=factory)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
def sample_provenance() -> Provenance:
    return Provenance(
        source_uri="https://example.com/doc.pdf",
        source_type=EvidenceType.DOCUMENT,
        creator_id="agent:test",
        confidence_score=0.85,
        extraction_method="llm:claude-sonnet-4-6",
        evidence_references=["chunk-001"],
    )


def make_assertion(
    subject: str = "ProductX",
    predicate: str = "has_capability",
    object_value: Any = "realtime-sync",
    domain: str = "product",
    state: KnowledgeState = KnowledgeState.CANDIDATE_LLM,
    tags: list[str] | None = None,
    provenance: Provenance | None = None,
) -> KnowledgeAssertion:
    prov = provenance or Provenance(
        source_uri="https://example.com",
        source_type=EvidenceType.DOCUMENT,
        creator_id="agent:test",
        confidence_score=0.8,
        extraction_method="llm:test",
    )
    return KnowledgeAssertion(
        subject=subject,
        predicate=predicate,
        object_value=object_value,
        object_type="string",
        domain=domain,
        ontology_class=f"{domain.capitalize()}.{predicate}",
        knowledge_store=KnowledgeStore.INTERNAL,
        state=state,
        provenance=prov,
        tags=tags or [],
    )


def make_workflow(
    assertion_id: str, state: KnowledgeState = KnowledgeState.CANDIDATE_LLM
) -> ApprovalWorkflow:
    return ApprovalWorkflow(
        assertion_id=assertion_id,
        initiated_by="agent:test",
        current_state=state,
    )


def make_audit_entry(assertion_id: str, workflow_id: str) -> AuditEntry:
    return AuditEntry(
        workflow_id=workflow_id,
        assertion_id=assertion_id,
        actor_id="agent:test",
        action=AuditAction.SUBMIT,
        to_state=KnowledgeState.CANDIDATE_LLM,
    )


# ------------------------------------------------------------------
# Assertions
# ------------------------------------------------------------------


async def test_save_and_get_assertion(sqlalchemy_store: SQLAlchemyKnowledgeStore) -> None:
    a = make_assertion()
    await sqlalchemy_store.save_assertion(a)
    loaded = await sqlalchemy_store.get_assertion(a.id)
    assert loaded is not None
    assert loaded.id == a.id
    assert loaded.subject == "ProductX"
    assert loaded.predicate == "has_capability"
    assert loaded.object_value == "realtime-sync"
    assert loaded.state == KnowledgeState.CANDIDATE_LLM
    assert loaded.domain == "product"
    assert loaded.provenance.creator_id == "agent:test"


async def test_get_assertion_not_found(sqlalchemy_store: SQLAlchemyKnowledgeStore) -> None:
    result = await sqlalchemy_store.get_assertion("01NONEXISTENT000000000000X")
    assert result is None


async def test_save_assertion_upsert(sqlalchemy_store: SQLAlchemyKnowledgeStore) -> None:
    a = make_assertion()
    await sqlalchemy_store.save_assertion(a)
    a.state = KnowledgeState.UNDER_REVIEW
    a.touch()
    await sqlalchemy_store.save_assertion(a)
    loaded = await sqlalchemy_store.get_assertion(a.id)
    assert loaded is not None
    assert loaded.state == KnowledgeState.UNDER_REVIEW


async def test_delete_assertion(sqlalchemy_store: SQLAlchemyKnowledgeStore) -> None:
    a = make_assertion()
    await sqlalchemy_store.save_assertion(a)
    await sqlalchemy_store.delete_assertion(a.id)
    assert await sqlalchemy_store.get_assertion(a.id) is None


async def test_list_assertions_no_filter(sqlalchemy_store: SQLAlchemyKnowledgeStore) -> None:
    a1 = make_assertion(subject="S1")
    a2 = make_assertion(subject="S2")
    await sqlalchemy_store.save_assertion(a1)
    await sqlalchemy_store.save_assertion(a2)
    results = await sqlalchemy_store.list_assertions(KnowledgeQuery())
    assert len(results) == 2


async def test_list_assertions_domain_filter(sqlalchemy_store: SQLAlchemyKnowledgeStore) -> None:
    a1 = make_assertion(domain="product")
    a2 = make_assertion(domain="risk")
    await sqlalchemy_store.save_assertion(a1)
    await sqlalchemy_store.save_assertion(a2)
    results = await sqlalchemy_store.list_assertions(KnowledgeQuery(domain="product"))
    assert len(results) == 1
    assert results[0].domain == "product"


async def test_list_assertions_state_filter(sqlalchemy_store: SQLAlchemyKnowledgeStore) -> None:
    a1 = make_assertion(state=KnowledgeState.CANDIDATE_LLM)
    a2 = make_assertion(state=KnowledgeState.UNDER_REVIEW)
    await sqlalchemy_store.save_assertion(a1)
    await sqlalchemy_store.save_assertion(a2)
    results = await sqlalchemy_store.list_assertions(
        KnowledgeQuery(states=[KnowledgeState.CANDIDATE_LLM])
    )
    assert len(results) == 1
    assert results[0].state == KnowledgeState.CANDIDATE_LLM


async def test_list_assertions_subject_filter(sqlalchemy_store: SQLAlchemyKnowledgeStore) -> None:
    a1 = make_assertion(subject="Alpha")
    a2 = make_assertion(subject="Beta")
    await sqlalchemy_store.save_assertion(a1)
    await sqlalchemy_store.save_assertion(a2)
    results = await sqlalchemy_store.list_assertions(KnowledgeQuery(subject="Alpha"))
    assert len(results) == 1
    assert results[0].subject == "Alpha"


async def test_list_assertions_predicate_filter(sqlalchemy_store: SQLAlchemyKnowledgeStore) -> None:
    a1 = make_assertion(predicate="has_owner")
    a2 = make_assertion(predicate="has_version")
    await sqlalchemy_store.save_assertion(a1)
    await sqlalchemy_store.save_assertion(a2)
    results = await sqlalchemy_store.list_assertions(KnowledgeQuery(predicate="has_owner"))
    assert len(results) == 1
    assert results[0].predicate == "has_owner"


async def test_list_assertions_limit_offset(sqlalchemy_store: SQLAlchemyKnowledgeStore) -> None:
    for i in range(5):
        await sqlalchemy_store.save_assertion(make_assertion(subject=f"Subject{i}"))
    page1 = await sqlalchemy_store.list_assertions(KnowledgeQuery(limit=3, offset=0))
    page2 = await sqlalchemy_store.list_assertions(KnowledgeQuery(limit=3, offset=3))
    assert len(page1) == 3
    assert len(page2) == 2


async def test_list_assertions_tags_filter(sqlalchemy_store: SQLAlchemyKnowledgeStore) -> None:
    a1 = make_assertion(subject="Tagged", tags=["important", "verified"])
    a2 = make_assertion(subject="Untagged", tags=[])
    await sqlalchemy_store.save_assertion(a1)
    await sqlalchemy_store.save_assertion(a2)
    results = await sqlalchemy_store.list_assertions(KnowledgeQuery(tags=["important"]))
    assert len(results) == 1
    assert results[0].subject == "Tagged"


# ------------------------------------------------------------------
# Workflows
# ------------------------------------------------------------------


async def test_save_and_get_workflow(sqlalchemy_store: SQLAlchemyKnowledgeStore) -> None:
    a = make_assertion()
    await sqlalchemy_store.save_assertion(a)
    w = make_workflow(a.id)
    await sqlalchemy_store.save_workflow(w)
    loaded = await sqlalchemy_store.get_workflow(w.id)
    assert loaded is not None
    assert loaded.id == w.id
    assert loaded.assertion_id == a.id
    assert loaded.current_state == KnowledgeState.CANDIDATE_LLM


async def test_get_workflow_not_found(sqlalchemy_store: SQLAlchemyKnowledgeStore) -> None:
    result = await sqlalchemy_store.get_workflow("01NONEXISTENT000000000000X")
    assert result is None


async def test_save_workflow_upsert(sqlalchemy_store: SQLAlchemyKnowledgeStore) -> None:
    a = make_assertion()
    await sqlalchemy_store.save_assertion(a)
    w = make_workflow(a.id)
    await sqlalchemy_store.save_workflow(w)
    w.current_state = KnowledgeState.UNDER_REVIEW
    await sqlalchemy_store.save_workflow(w)
    loaded = await sqlalchemy_store.get_workflow(w.id)
    assert loaded is not None
    assert loaded.current_state == KnowledgeState.UNDER_REVIEW


async def test_get_workflow_by_assertion(sqlalchemy_store: SQLAlchemyKnowledgeStore) -> None:
    a = make_assertion()
    await sqlalchemy_store.save_assertion(a)
    w = make_workflow(a.id)
    await sqlalchemy_store.save_workflow(w)
    loaded = await sqlalchemy_store.get_workflow_by_assertion(a.id)
    assert loaded is not None
    assert loaded.id == w.id


async def test_list_workflows_no_filter(sqlalchemy_store: SQLAlchemyKnowledgeStore) -> None:
    for i in range(3):
        a = make_assertion(subject=f"S{i}")
        await sqlalchemy_store.save_assertion(a)
        await sqlalchemy_store.save_workflow(make_workflow(a.id))
    results = await sqlalchemy_store.list_workflows()
    assert len(results) == 3


async def test_list_workflows_state_filter(sqlalchemy_store: SQLAlchemyKnowledgeStore) -> None:
    a1 = make_assertion(subject="S1")
    a2 = make_assertion(subject="S2")
    await sqlalchemy_store.save_assertion(a1)
    await sqlalchemy_store.save_assertion(a2)
    await sqlalchemy_store.save_workflow(make_workflow(a1.id, KnowledgeState.CANDIDATE_LLM))
    await sqlalchemy_store.save_workflow(make_workflow(a2.id, KnowledgeState.UNDER_REVIEW))
    results = await sqlalchemy_store.list_workflows(state=KnowledgeState.UNDER_REVIEW)
    assert len(results) == 1
    assert results[0].current_state == KnowledgeState.UNDER_REVIEW


# ------------------------------------------------------------------
# Audit entries
# ------------------------------------------------------------------


async def test_append_and_list_audit_entry(sqlalchemy_store: SQLAlchemyKnowledgeStore) -> None:
    a = make_assertion()
    w = make_workflow(a.id)
    await sqlalchemy_store.save_assertion(a)
    await sqlalchemy_store.save_workflow(w)
    entry = make_audit_entry(a.id, w.id)
    await sqlalchemy_store.append_audit_entry(entry)
    entries = await sqlalchemy_store.list_audit_entries(a.id)
    assert len(entries) == 1
    assert entries[0].id == entry.id
    assert entries[0].action == AuditAction.SUBMIT


async def test_audit_entries_ordered_by_timestamp(
    sqlalchemy_store: SQLAlchemyKnowledgeStore,
) -> None:
    a = make_assertion()
    w = make_workflow(a.id)
    await sqlalchemy_store.save_assertion(a)
    await sqlalchemy_store.save_workflow(w)
    t0 = utcnow()
    e1 = AuditEntry(
        workflow_id=w.id,
        assertion_id=a.id,
        actor_id="a",
        action=AuditAction.SUBMIT,
        timestamp=t0,
    )
    e2 = AuditEntry(
        workflow_id=w.id,
        assertion_id=a.id,
        actor_id="b",
        action=AuditAction.TRANSITION,
        timestamp=t0 + timedelta(seconds=1),
    )
    await sqlalchemy_store.append_audit_entry(e1)
    await sqlalchemy_store.append_audit_entry(e2)
    entries = await sqlalchemy_store.list_audit_entries(a.id)
    assert entries[0].actor_id == "a"
    assert entries[1].actor_id == "b"


async def test_audit_entry_append_only(sqlalchemy_store: SQLAlchemyKnowledgeStore) -> None:
    a = make_assertion()
    w = make_workflow(a.id)
    await sqlalchemy_store.save_assertion(a)
    await sqlalchemy_store.save_workflow(w)
    e1 = make_audit_entry(a.id, w.id)
    e2 = AuditEntry(
        workflow_id=w.id,
        assertion_id=a.id,
        actor_id="agent:test",
        action=AuditAction.TRANSITION,
        to_state=KnowledgeState.UNDER_REVIEW,
    )
    await sqlalchemy_store.append_audit_entry(e1)
    await sqlalchemy_store.append_audit_entry(e2)
    entries = await sqlalchemy_store.list_audit_entries(a.id)
    assert len(entries) == 2


# ------------------------------------------------------------------
# Full lifecycle via ApprovalEngine
# ------------------------------------------------------------------


async def test_full_lifecycle_with_sqlalchemy_store(
    sqlalchemy_store: SQLAlchemyKnowledgeStore,
) -> None:
    config = EscalationConfig(trusted_expert_domains=["product"])
    engine = ApprovalEngine(store=sqlalchemy_store, config=config)
    prov = Provenance(
        source_uri="https://example.com",
        source_type=EvidenceType.DOCUMENT,
        creator_id="agent:test",
        confidence_score=0.8,
        extraction_method="llm:test",
    )
    assertion = await engine.submit_candidate(
        subject="ProductX",
        predicate="has_capability",
        object_value="offline-mode",
        object_type="string",
        domain="product",
        ontology_class="Product.capability",
        knowledge_store=KnowledgeStore.INTERNAL,
        provenance=prov,
        candidate_state=KnowledgeState.CANDIDATE_LLM,
    )
    await engine.submit_for_review(assertion.id, actor_id="agent:test")
    approved = await engine.approve(assertion.id, reviewer_id="user:alice")
    assert approved.state == KnowledgeState.APPROVED

    trail = await engine.get_audit_trail(assertion.id)
    assert len(trail) >= 3
    actions = {e.action.value for e in trail}
    assert "SUBMIT" in actions
    assert "TRANSITION" in actions

    results = await sqlalchemy_store.list_assertions(KnowledgeQuery.approved(domain="product"))
    assert len(results) == 1
    assert results[0].id == assertion.id


# ------------------------------------------------------------------
# Roundtrip fidelity
# ------------------------------------------------------------------


async def test_provenance_roundtrip_all_fields(
    sqlalchemy_store: SQLAlchemyKnowledgeStore,
) -> None:
    now = utcnow()
    prov = Provenance(
        source_uri="https://example.com",
        source_type=EvidenceType.EXPERT,
        creator_id="user:expert",
        confidence_score=0.99,
        extraction_method="expert:direct",
        evidence_references=["ref-1", "ref-2"],
        reviewer_id="user:alice",
        review_decision=ApprovalDecision.APPROVED,
        review_notes="Verified.",
        reviewed_at=now,
        valid_from=now,
        valid_until=now + timedelta(days=365),
        version=2,
        parent_assertion_id="01PARENT000000000000000000",
        metadata={"source_page": 42, "tags": ["important"]},
    )
    a = KnowledgeAssertion(
        subject="S",
        predicate="p",
        object_value="v",
        object_type="string",
        domain="product",
        ontology_class="Product.p",
        knowledge_store=KnowledgeStore.RESTRICTED,
        state=KnowledgeState.APPROVED,
        provenance=prov,
    )
    await sqlalchemy_store.save_assertion(a)
    loaded = await sqlalchemy_store.get_assertion(a.id)
    assert loaded is not None
    lp = loaded.provenance
    assert lp.reviewer_id == "user:alice"
    assert lp.review_decision == ApprovalDecision.APPROVED
    assert lp.review_notes == "Verified."
    assert lp.version == 2
    assert lp.parent_assertion_id == "01PARENT000000000000000000"
    assert lp.metadata == {"source_page": 42, "tags": ["important"]}
    assert lp.evidence_references == ["ref-1", "ref-2"]


async def test_object_value_types_roundtrip(
    sqlalchemy_store: SQLAlchemyKnowledgeStore,
) -> None:
    prov = Provenance(
        source_uri="https://example.com",
        source_type=EvidenceType.SYSTEM,
        creator_id="agent:test",
        confidence_score=0.9,
        extraction_method="rule:test",
    )
    values: list[tuple[Any, str]] = [
        ("hello", "string"),
        (3.14, "float"),
        (42, "integer"),
        (True, "boolean"),
        ({"key": "val"}, "json"),
        ([1, 2, 3], "json"),
    ]
    for val, obj_type in values:
        a = KnowledgeAssertion(
            subject="TypeTest",
            predicate=f"has_{obj_type}",
            object_value=val,
            object_type=obj_type,
            domain="test",
            ontology_class=f"Test.{obj_type}",
            knowledge_store=KnowledgeStore.INTERNAL,
            state=KnowledgeState.CANDIDATE_RULE,
            provenance=prov,
        )
        await sqlalchemy_store.save_assertion(a)
        loaded = await sqlalchemy_store.get_assertion(a.id)
        assert loaded is not None, f"Expected loaded assertion for type {obj_type}"
        assert loaded.object_value == val, (
            f"Roundtrip failed for type {obj_type}: {loaded.object_value!r} != {val!r}"
        )


async def test_isinstance_check(sqlalchemy_store: SQLAlchemyKnowledgeStore) -> None:
    assert isinstance(sqlalchemy_store, AbstractKnowledgeStore)


async def test_workflow_reviewer_assignments_roundtrip(
    sqlalchemy_store: SQLAlchemyKnowledgeStore,
) -> None:
    a = make_assertion()
    await sqlalchemy_store.save_assertion(a)
    w = ApprovalWorkflow(
        assertion_id=a.id,
        initiated_by="agent:test",
        current_state=KnowledgeState.UNDER_REVIEW,
        reviewer_assignments=[
            ReviewerAssignment(reviewer_id="user:alice", accepted=True, is_senior=True),
            ReviewerAssignment(reviewer_id="user:bob"),
        ],
        escalation_level=1,
        escalation_reason="High confidence required",
        decision=ApprovalDecision.APPROVED,
        decided_by="user:alice",
        notes="All good",
    )
    await sqlalchemy_store.save_workflow(w)
    loaded = await sqlalchemy_store.get_workflow(w.id)
    assert loaded is not None
    assert len(loaded.reviewer_assignments) == 2
    assert loaded.reviewer_assignments[0].reviewer_id == "user:alice"
    assert loaded.reviewer_assignments[0].accepted is True
    assert loaded.reviewer_assignments[0].is_senior is True
    assert loaded.escalation_level == 1
    assert loaded.decision == ApprovalDecision.APPROVED
    assert loaded.notes == "All good"
