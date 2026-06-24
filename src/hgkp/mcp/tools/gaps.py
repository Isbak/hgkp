from __future__ import annotations

from typing import Any

from hgkp.approval.engine import ApprovalEngine
from hgkp.stores.query import KnowledgeQuery


async def identify_knowledge_gaps(
    engine: ApprovalEngine,
    domain: str,
    subject: str,
    expected_predicates: list[str],
) -> dict[str, Any]:
    """Identify missing knowledge for a given subject in a domain.

    Compares the set of expected predicates against what is already approved,
    returning which predicates are missing or only have candidates (not yet approved).
    """
    approved_query = KnowledgeQuery.approved(domain=domain)
    approved_query.subject = subject
    approved = await engine._store.list_assertions(approved_query)
    approved_predicates = {a.predicate for a in approved}

    all_query = KnowledgeQuery(domain=domain, subject=subject)
    all_assertions = await engine._store.list_assertions(all_query)
    candidate_predicates = {
        a.predicate for a in all_assertions if a.predicate not in approved_predicates
    }

    gaps = []
    for predicate in expected_predicates:
        if predicate in approved_predicates:
            status = "approved"
        elif predicate in candidate_predicates:
            status = "candidate_pending_review"
        else:
            status = "missing"
        gaps.append({"predicate": predicate, "status": status})

    missing_count = sum(1 for g in gaps if g["status"] == "missing")
    return {
        "domain": domain,
        "subject": subject,
        "total_expected": len(expected_predicates),
        "missing": missing_count,
        "gaps": gaps,
        "coverage_pct": round(
            100 * (len(expected_predicates) - missing_count) / max(len(expected_predicates), 1),
            1,
        ),
    }
