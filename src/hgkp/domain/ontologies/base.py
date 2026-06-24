from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from ulid import ULID

from hgkp.domain.enums import utcnow


class OntologyClass(BaseModel):
    """Base model for all domain ontology entities."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: str(ULID()))
    name: str = Field(min_length=1)
    description: str = ""
    domain: str = Field(min_length=1)
    ontology_class: str = Field(min_length=1)
    parent_class: str | None = None
    created_at: datetime = Field(default_factory=utcnow)
    tags: list[str] = Field(default_factory=list)
