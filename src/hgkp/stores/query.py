from dataclasses import dataclass, field

from hgkp.domain.enums import KnowledgeState, KnowledgeStore


@dataclass
class KnowledgeQuery:
    """Builder for filtering assertions from a KnowledgeStore."""

    domain: str | None = None
    subject: str | None = None
    predicate: str | None = None
    states: list[KnowledgeState] = field(default_factory=list)
    knowledge_store: KnowledgeStore | None = None
    tags: list[str] = field(default_factory=list)
    limit: int = 100
    offset: int = 0

    @classmethod
    def approved(cls, domain: str | None = None) -> "KnowledgeQuery":
        """Shorthand for querying only approved (trusted) knowledge."""
        return cls(domain=domain, states=[KnowledgeState.APPROVED])

    @classmethod
    def pending_review(cls, domain: str | None = None) -> "KnowledgeQuery":
        """Shorthand for querying assertions awaiting human review."""
        return cls(domain=domain, states=[KnowledgeState.UNDER_REVIEW])
