import pytest

from hgkp.approval.engine import ApprovalEngine
from hgkp.domain.enums import KnowledgeState, KnowledgeStore
from hgkp.mcp.tools.gaps import identify_knowledge_gaps
from hgkp.mcp.tools.query import get_assertion, query_approved_knowledge
from hgkp.mcp.tools.review import get_workflow_status, list_pending_review
from hgkp.mcp.tools.submit import submit_candidate_knowledge
from hgkp.stores.memory import InMemoryKnowledgeStore


@pytest.fixture
def engine():
    return ApprovalEngine(store=InMemoryKnowledgeStore())


@pytest.mark.asyncio
async def test_submit_candidate_tool(engine):
    result = await submit_candidate_knowledge(
        engine=engine,
        subject="ProductX",
        predicate="has_capability",
        object_value="realtime-sync",
        object_type="string",
        domain="product",
        ontology_class="Product.capability",
        knowledge_store=KnowledgeStore.INTERNAL,
        source_uri="https://example.com/doc",
        creator_id="agent:claude",
        confidence_score=0.85,
        extraction_method="llm:claude-sonnet-4-6",
    )
    assert "assertion_id" in result
    assert result["state"] == KnowledgeState.CANDIDATE_LLM
    assert "Awaiting human review" in result["message"]


@pytest.mark.asyncio
async def test_query_approved_returns_only_approved(engine, sample_provenance):
    # Submit a candidate — should not appear in approved query
    from hgkp.mcp.tools.submit import submit_candidate_knowledge as submit

    await submit(
        engine=engine,
        subject="ProductX",
        predicate="has_capability",
        object_value="v",
        object_type="string",
        domain="product",
        ontology_class="Product.capability",
        knowledge_store=KnowledgeStore.INTERNAL,
        source_uri="https://example.com/doc",
        creator_id="agent:test",
        confidence_score=0.8,
        extraction_method="llm:test",
    )
    result = await query_approved_knowledge(engine=engine)
    assert result["count"] == 0


@pytest.mark.asyncio
async def test_get_assertion_not_found(engine):
    result = await get_assertion(engine=engine, assertion_id="nonexistent-id")
    assert "error" in result


@pytest.mark.asyncio
async def test_list_pending_review_empty(engine):
    result = await list_pending_review(engine=engine)
    assert result["count"] == 0
    assert result["pending"] == []


@pytest.mark.asyncio
async def test_identify_knowledge_gaps(engine):
    result = await identify_knowledge_gaps(
        engine=engine,
        domain="product",
        subject="ProductX",
        expected_predicates=["has_capability", "has_owner", "has_version"],
    )
    assert result["missing"] == 3
    assert result["coverage_pct"] == 0.0
    assert len(result["gaps"]) == 3
    assert all(g["status"] == "missing" for g in result["gaps"])


@pytest.mark.asyncio
async def test_workflow_status_not_found(engine):
    result = await get_workflow_status(engine=engine, assertion_id="nonexistent")
    assert "error" in result
