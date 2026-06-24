from __future__ import annotations

try:
    from fastapi import APIRouter, HTTPException
except ImportError as exc:
    raise ImportError(
        "fastapi is required for this integration. Install with: pip install hgkp[fastapi]"
    ) from exc

from hgkp.approval.engine import ApprovalEngine
from hgkp.domain.enums import EvidenceType, KnowledgeState
from hgkp.domain.provenance import Provenance
from hgkp.integrations.fastapi.schemas import (
    ApproveRequest,
    AssertionResponse,
    RejectRequest,
    SubmitCandidateRequest,
    WorkflowResponse,
)
from hgkp.stores.query import KnowledgeQuery


def create_router(engine: ApprovalEngine) -> APIRouter:
    """Create an APIRouter pre-wired to the given ApprovalEngine.

    Mount this on your FastAPI app:
        app.include_router(create_router(engine), prefix="/knowledge")
    """
    router = APIRouter(tags=["knowledge"])

    @router.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "service": "hgkp"}

    @router.post("/assertions", response_model=AssertionResponse, status_code=201)
    async def submit_candidate(body: SubmitCandidateRequest) -> AssertionResponse:
        provenance = Provenance(
            source_uri=body.source_uri,
            source_type=EvidenceType.SYSTEM,
            creator_id=body.creator_id,
            confidence_score=body.confidence_score,
            extraction_method=body.extraction_method,
            evidence_references=body.evidence_references,
        )
        assertion = await engine.submit_candidate(
            subject=body.subject,
            predicate=body.predicate,
            object_value=body.object_value,
            object_type=body.object_type,
            domain=body.domain,
            ontology_class=body.ontology_class,
            knowledge_store=body.knowledge_store,
            provenance=provenance,
            candidate_state=KnowledgeState.CANDIDATE_LLM,
        )
        return _assertion_to_response(assertion)

    @router.get("/assertions")
    async def list_assertions(
        domain: str | None = None,
        state: str | None = None,
        limit: int = 50,
    ) -> list[AssertionResponse]:
        states = [KnowledgeState(state)] if state else []
        query = KnowledgeQuery(domain=domain, states=states, limit=limit)
        assertions = await engine._store.list_assertions(query)
        return [_assertion_to_response(a) for a in assertions]

    @router.get("/assertions/{assertion_id}", response_model=AssertionResponse)
    async def get_assertion(assertion_id: str) -> AssertionResponse:
        assertion = await engine._store.get_assertion(assertion_id)
        if assertion is None:
            raise HTTPException(status_code=404, detail=f"Assertion not found: {assertion_id}")
        return _assertion_to_response(assertion)

    @router.post("/assertions/{assertion_id}/submit-for-review")
    async def submit_for_review(assertion_id: str, actor_id: str) -> WorkflowResponse:
        try:
            workflow = await engine.submit_for_review(assertion_id, actor_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return _workflow_to_response(workflow)

    @router.post("/assertions/{assertion_id}/approve", response_model=AssertionResponse)
    async def approve(assertion_id: str, body: ApproveRequest) -> AssertionResponse:
        try:
            assertion = await engine.approve(assertion_id, body.reviewer_id, body.notes)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return _assertion_to_response(assertion)

    @router.post("/assertions/{assertion_id}/reject", response_model=AssertionResponse)
    async def reject(assertion_id: str, body: RejectRequest) -> AssertionResponse:
        try:
            assertion = await engine.reject(assertion_id, body.reviewer_id, body.notes)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return _assertion_to_response(assertion)

    @router.get("/assertions/{assertion_id}/workflow", response_model=WorkflowResponse)
    async def get_workflow(assertion_id: str) -> WorkflowResponse:
        workflow = await engine._store.get_workflow_by_assertion(assertion_id)
        if workflow is None:
            raise HTTPException(status_code=404, detail=f"No workflow for: {assertion_id}")
        return _workflow_to_response(workflow)

    return router


def _assertion_to_response(assertion: object) -> AssertionResponse:
    from hgkp.domain.assertion import KnowledgeAssertion

    assert isinstance(assertion, KnowledgeAssertion)
    return AssertionResponse(
        id=assertion.id,
        subject=assertion.subject,
        predicate=assertion.predicate,
        object_value=assertion.object_value,
        object_type=assertion.object_type,
        domain=assertion.domain,
        ontology_class=assertion.ontology_class,
        knowledge_store=assertion.knowledge_store,
        state=assertion.state,
        confidence_score=assertion.provenance.confidence_score,
        creator_id=assertion.provenance.creator_id,
        reviewer_id=assertion.provenance.reviewer_id,
        review_decision=assertion.provenance.review_decision,
        tags=assertion.tags,
        created_at=assertion.created_at,
        updated_at=assertion.updated_at,
    )


def _workflow_to_response(workflow: object) -> WorkflowResponse:
    from hgkp.domain.approval import ApprovalWorkflow

    assert isinstance(workflow, ApprovalWorkflow)
    return WorkflowResponse(
        id=workflow.id,
        assertion_id=workflow.assertion_id,
        current_state=workflow.current_state,
        is_open=workflow.is_open,
        initiated_by=workflow.initiated_by,
        initiated_at=workflow.initiated_at,
        escalation_level=workflow.escalation_level,
        decision=workflow.decision,
        decided_by=workflow.decided_by,
        notes=workflow.notes,
    )
