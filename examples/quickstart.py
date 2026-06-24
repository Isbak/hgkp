"""Quickstart: submit candidate knowledge and query approved knowledge."""

import asyncio

from hgkp import ApprovalEngine, EvidenceType, KnowledgeState, KnowledgeStore, Provenance
from hgkp.stores import InMemoryKnowledgeStore


async def main() -> None:
    store = InMemoryKnowledgeStore()
    engine = ApprovalEngine(store=store)

    # 1. An AI agent submits a candidate assertion
    provenance = Provenance(
        source_uri="https://confluence.example.com/productx/spec",
        source_type=EvidenceType.DOCUMENT,
        creator_id="agent:my-agent",
        confidence_score=0.87,
        extraction_method="llm:claude-sonnet-4-6",
    )

    assertion = await engine.submit_candidate(
        subject="ProductX",
        predicate="has_capability",
        object_value="real-time-sync",
        object_type="string",
        domain="product",
        ontology_class="Product.capability",
        knowledge_store=KnowledgeStore.INTERNAL,
        provenance=provenance,
        candidate_state=KnowledgeState.CANDIDATE_LLM,
    )
    print(f"Submitted: {assertion.id} ({assertion.state})")

    # 2. Submit for human review
    await engine.submit_for_review(assertion.id, actor_id="agent:my-agent")
    print(f"Under review: {assertion.id}")

    # 3. Human approves (in a real system, this happens via a UI or API call)
    approved = await engine.approve(
        assertion.id,
        reviewer_id="user:alice@example.com",
        notes="Verified against v3.2 product spec",
    )
    print(f"Approved: {approved.id} — now trusted knowledge")

    # 4. Query trusted knowledge
    trusted = await engine.list_approved(domain="product")
    print(f"Trusted assertions in 'product' domain: {len(trusted)}")
    for a in trusted:
        print(f"  {a.subject} → {a.predicate} = {a.object_value!r}")


if __name__ == "__main__":
    asyncio.run(main())
