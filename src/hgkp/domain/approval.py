from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field
from ulid import ULID

from hgkp.domain.enums import ApprovalDecision, AuditAction, KnowledgeState, utcnow


class ReviewerAssignment(BaseModel):
    model_config = ConfigDict(frozen=True)

    reviewer_id: str
    assigned_at: datetime = Field(default_factory=utcnow)
    due_at: datetime | None = None
    accepted: bool = False
    is_senior: bool = False


class ApprovalWorkflow(BaseModel):
    """Tracks the full review lifecycle for a single KnowledgeAssertion."""

    model_config = ConfigDict(validate_assignment=True)

    id: str = Field(default_factory=lambda: str(ULID()))
    assertion_id: str
    initiated_by: str
    initiated_at: datetime = Field(default_factory=utcnow)
    current_state: KnowledgeState
    reviewer_assignments: list[ReviewerAssignment] = Field(default_factory=list)
    escalation_level: int = Field(default=0, ge=0)
    escalation_reason: str | None = None
    decision: ApprovalDecision | None = None
    decided_at: datetime | None = None
    decided_by: str | None = None
    notes: str | None = None

    @property
    def is_open(self) -> bool:
        return self.decision is None

    @property
    def active_reviewer_ids(self) -> list[str]:
        return [a.reviewer_id for a in self.reviewer_assignments if a.accepted]


class AuditEntry(BaseModel):
    """Immutable record of every state change and action — never deleted or modified."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: str(ULID()))
    workflow_id: str
    assertion_id: str
    actor_id: str
    action: AuditAction
    from_state: KnowledgeState | None = None
    to_state: KnowledgeState | None = None
    timestamp: datetime = Field(default_factory=utcnow)
    details: dict[str, Any] = Field(default_factory=dict)
