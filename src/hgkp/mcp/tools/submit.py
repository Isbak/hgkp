from __future__ import annotations

from typing import Any

from hgkp.approval.engine import ApprovalEngine
from hgkp.domain.enums import EvidenceType, KnowledgeState, KnowledgeStore
from hgkp.domain.provenance import Provenance


async def submit_candidate_knowledge(
    engine: ApprovalEngine,
    subject: str,
    predicate: str,
    object_value: Any,
    object_type: str,
    domain: str,
    ontology_class: str,
    knowledge_store: str,
    source_uri: str,
    creator_id: str,
    confidence_score: float,
    extraction_method: str,
    evidence_references: list[str] | None = None,
    tags: list[str] | None = None,
) -> dict[str, Any]:
    """Submit a candidate knowledge assertion for human review.

    AI agents call this to propose new knowledge. The assertion enters the
    CANDIDATE_LLM state and must be approved by a human before becoming trusted.
    """
    provenance = Provenance(
        source_uri=source_uri,
        source_type=EvidenceType.SYSTEM,
        creator_id=creator_id,
        confidence_score=confidence_score,
        extraction_method=extraction_method,
        evidence_references=evidence_references or [],
    )

    assertion = await engine.submit_candidate(
        subject=subject,
        predicate=predicate,
        object_value=object_value,
        object_type=object_type,
        domain=domain,
        ontology_class=ontology_class,
        knowledge_store=KnowledgeStore(knowledge_store),
        provenance=provenance,
        candidate_state=KnowledgeState.CANDIDATE_LLM,
    )

    return {
        "assertion_id": assertion.id,
        "state": assertion.state,
        "subject": assertion.subject,
        "predicate": assertion.predicate,
        "object_value": assertion.object_value,
        "confidence_score": assertion.provenance.confidence_score,
        "message": (
            f"Candidate assertion submitted (id={assertion.id}). "
            "Awaiting human review before promotion to trusted knowledge."
        ),
    }
