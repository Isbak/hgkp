from dataclasses import dataclass, field


@dataclass
class EscalationConfig:
    """Configurable thresholds for the escalation policy."""

    # Confidence below this triggers a senior reviewer requirement
    low_confidence_threshold: float = 0.7
    # Confidence below this triggers committee-level review
    very_low_confidence_threshold: float = 0.5
    # Domains where CANDIDATE_EXPERT can bypass UNDER_REVIEW → APPROVED directly
    trusted_expert_domains: list[str] = field(default_factory=list)


def requires_senior_reviewer(confidence_score: float, config: EscalationConfig) -> bool:
    return confidence_score < config.low_confidence_threshold


def requires_committee_review(confidence_score: float, config: EscalationConfig) -> bool:
    return confidence_score < config.very_low_confidence_threshold


def expert_can_self_approve(domain: str, config: EscalationConfig) -> bool:
    """Return True if an expert assertion in this domain can skip UNDER_REVIEW."""
    return domain in config.trusted_expert_domains
