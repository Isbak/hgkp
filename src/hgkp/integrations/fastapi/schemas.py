from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from hgkp.domain.enums import ApprovalDecision, KnowledgeState, KnowledgeStore


class SubmitCandidateRequest(BaseModel):
    subject: str
    predicate: str
    object_value: Any
    object_type: str = "string"
    domain: str
    ontology_class: str
    knowledge_store: KnowledgeStore = KnowledgeStore.INTERNAL
    source_uri: str
    creator_id: str
    confidence_score: float = Field(ge=0.0, le=1.0)
    extraction_method: str
    evidence_references: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class AssertionResponse(BaseModel):
    id: str
    subject: str
    predicate: str
    object_value: Any
    object_type: str
    domain: str
    ontology_class: str
    knowledge_store: KnowledgeStore
    state: KnowledgeState
    confidence_score: float
    creator_id: str
    reviewer_id: str | None
    review_decision: ApprovalDecision | None
    tags: list[str]
    created_at: datetime
    updated_at: datetime


class ApproveRequest(BaseModel):
    reviewer_id: str
    notes: str | None = None


class RejectRequest(BaseModel):
    reviewer_id: str
    notes: str | None = None


class WorkflowResponse(BaseModel):
    id: str
    assertion_id: str
    current_state: KnowledgeState
    is_open: bool
    initiated_by: str
    initiated_at: datetime
    escalation_level: int
    decision: ApprovalDecision | None
    decided_by: str | None
    notes: str | None
