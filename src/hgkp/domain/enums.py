from datetime import UTC, datetime
from enum import StrEnum


class KnowledgeState(StrEnum):
    MISSING = "MISSING"
    CANDIDATE_LLM = "CANDIDATE_LLM"
    CANDIDATE_RULE = "CANDIDATE_RULE"
    CANDIDATE_EXPERT = "CANDIDATE_EXPERT"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    SUPERSEDED = "SUPERSEDED"
    ARCHIVED = "ARCHIVED"


class KnowledgeStore(StrEnum):
    PUBLIC = "PUBLIC"
    INTERNAL = "INTERNAL"
    RESTRICTED = "RESTRICTED"
    DOMAIN = "DOMAIN"


class EvidenceType(StrEnum):
    DOCUMENT = "DOCUMENT"
    WEB = "WEB"
    DATABASE = "DATABASE"
    EXPERT = "EXPERT"
    SYSTEM = "SYSTEM"


class ApprovalDecision(StrEnum):
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    ESCALATED = "ESCALATED"
    DEFERRED = "DEFERRED"


class AuditAction(StrEnum):
    SUBMIT = "SUBMIT"
    TRANSITION = "TRANSITION"
    ASSIGN_REVIEWER = "ASSIGN_REVIEWER"
    ESCALATE = "ESCALATE"
    COMMENT = "COMMENT"


def utcnow() -> datetime:
    """Return current UTC time as a naive datetime (Python 3.12+ compatible)."""
    return datetime.now(UTC).replace(tzinfo=None)
