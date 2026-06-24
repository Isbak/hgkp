from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator
from ulid import ULID

from hgkp.domain.enums import ApprovalDecision, EvidenceType, utcnow


class Provenance(BaseModel):
    """Immutable record of an assertion's origin, creator, and approval decision."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: str(ULID()))
    source_uri: str
    source_type: EvidenceType
    creator_id: str
    created_at: datetime = Field(default_factory=utcnow)
    confidence_score: float = Field(ge=0.0, le=1.0)
    # Describes how the assertion was extracted: "llm:claude-sonnet-4-6", "rule:product-v1", etc.
    extraction_method: str
    evidence_references: list[str] = Field(default_factory=list)
    reviewer_id: str | None = None
    review_decision: ApprovalDecision | None = None
    review_notes: str | None = None
    reviewed_at: datetime | None = None
    valid_from: datetime | None = None
    valid_until: datetime | None = None
    version: int = Field(default=1, ge=1)
    parent_assertion_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("confidence_score")
    @classmethod
    def round_confidence(cls, v: float) -> float:
        return round(v, 4)

    def with_review(
        self,
        reviewer_id: str,
        decision: ApprovalDecision,
        notes: str | None = None,
        reviewed_at: datetime | None = None,
    ) -> Provenance:
        """Return a new Provenance with review fields populated (frozen model)."""
        return self.model_copy(
            update={
                "reviewer_id": reviewer_id,
                "review_decision": decision,
                "review_notes": notes,
                "reviewed_at": reviewed_at or utcnow(),
            }
        )
