from __future__ import annotations

from typing import Any

from hgkp.approval.engine import ApprovalEngine
from hgkp.stores.query import KnowledgeQuery


async def query_approved_knowledge(
    engine: ApprovalEngine,
    domain: str | None = None,
    subject: str | None = None,
    predicate: str | None = None,
    limit: int = 20,
) -> dict[str, Any]:
    """Query trusted (APPROVED) knowledge from the knowledge store.

    Only approved assertions are returned — candidate or rejected assertions
    are never surfaced via this tool.
    """
    query = KnowledgeQuery.approved(domain=domain)
    query.subject = subject
    query.predicate = predicate
    query.limit = limit

    assertions = await engine._store.list_assertions(query)

    return {
        "count": len(assertions),
        "assertions": [
            {
                "id": a.id,
                "subject": a.subject,
                "predicate": a.predicate,
                "object_value": a.object_value,
                "object_type": a.object_type,
                "domain": a.domain,
                "ontology_class": a.ontology_class,
                "confidence_score": a.provenance.confidence_score,
                "reviewed_by": a.provenance.reviewer_id,
                "tags": a.tags,
            }
            for a in assertions
        ],
    }


async def get_assertion(
    engine: ApprovalEngine,
    assertion_id: str,
) -> dict[str, Any]:
    """Get the full details of a single assertion including state and provenance."""
    assertion = await engine._store.get_assertion(assertion_id)
    if assertion is None:
        return {"error": f"Assertion not found: {assertion_id}"}

    return {
        "id": assertion.id,
        "subject": assertion.subject,
        "predicate": assertion.predicate,
        "object_value": assertion.object_value,
        "object_type": assertion.object_type,
        "domain": assertion.domain,
        "ontology_class": assertion.ontology_class,
        "knowledge_store": assertion.knowledge_store,
        "state": assertion.state,
        "tags": assertion.tags,
        "provenance": {
            "source_uri": assertion.provenance.source_uri,
            "creator_id": assertion.provenance.creator_id,
            "confidence_score": assertion.provenance.confidence_score,
            "extraction_method": assertion.provenance.extraction_method,
            "reviewer_id": assertion.provenance.reviewer_id,
            "review_decision": assertion.provenance.review_decision,
        },
        "created_at": assertion.created_at.isoformat(),
        "updated_at": assertion.updated_at.isoformat(),
    }
