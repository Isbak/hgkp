from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator
from ulid import ULID

from hgkp.domain.enums import KnowledgeState, KnowledgeStore, utcnow
from hgkp.domain.provenance import Provenance


class KnowledgeAssertion(BaseModel):
    """The core unit of knowledge in HGKP.

    Represents a single subject-predicate-value triple with full provenance,
    approval state, and lifecycle history.
    """

    model_config = ConfigDict(validate_assignment=True)

    id: str = Field(default_factory=lambda: str(ULID()))
    subject: str = Field(min_length=1)
    predicate: str = Field(min_length=1)
    object_value: Any
    object_type: str = Field(min_length=1)  # "string", "float", "entity_ref", "json", etc.
    domain: str = Field(min_length=1)  # ontology domain: "product", "risk", "process", etc.
    ontology_class: str = Field(min_length=1)  # e.g., "Product.capability"
    knowledge_store: KnowledgeStore
    state: KnowledgeState = KnowledgeState.MISSING
    provenance: Provenance
    tags: list[str] = Field(default_factory=list)
    embedding_vector: list[float] | None = None
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)

    @model_validator(mode="after")
    def approved_requires_reviewer(self) -> KnowledgeAssertion:
        if self.state == KnowledgeState.APPROVED and self.provenance.reviewer_id is None:
            raise ValueError("APPROVED assertions must have a reviewer_id in provenance")
        return self

    def touch(self) -> None:
        """Update the updated_at timestamp after a mutation."""
        self.updated_at = utcnow()
