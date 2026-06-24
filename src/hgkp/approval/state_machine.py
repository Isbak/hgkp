from hgkp.domain.enums import KnowledgeState

# Directed graph of valid state transitions.
# This table encodes the core governance contract — do not modify without updating tests.
VALID_TRANSITIONS: dict[KnowledgeState, frozenset[KnowledgeState]] = {
    KnowledgeState.MISSING: frozenset(
        {
            KnowledgeState.CANDIDATE_LLM,
            KnowledgeState.CANDIDATE_RULE,
            KnowledgeState.CANDIDATE_EXPERT,
        }
    ),
    KnowledgeState.CANDIDATE_LLM: frozenset(
        {
            KnowledgeState.UNDER_REVIEW,
            KnowledgeState.REJECTED,
        }
    ),
    KnowledgeState.CANDIDATE_RULE: frozenset(
        {
            KnowledgeState.UNDER_REVIEW,
            KnowledgeState.REJECTED,
        }
    ),
    # Trusted experts can bypass the UNDER_REVIEW gate when confidence is high
    KnowledgeState.CANDIDATE_EXPERT: frozenset(
        {
            KnowledgeState.UNDER_REVIEW,
            KnowledgeState.APPROVED,
            KnowledgeState.REJECTED,
        }
    ),
    KnowledgeState.UNDER_REVIEW: frozenset(
        {
            KnowledgeState.APPROVED,
            KnowledgeState.REJECTED,
        }
    ),
    KnowledgeState.APPROVED: frozenset(
        {
            KnowledgeState.SUPERSEDED,
            KnowledgeState.ARCHIVED,
        }
    ),
    # A rejected assertion can be revised by an expert and resubmitted
    KnowledgeState.REJECTED: frozenset(
        {
            KnowledgeState.CANDIDATE_EXPERT,
        }
    ),
    KnowledgeState.SUPERSEDED: frozenset(
        {
            KnowledgeState.ARCHIVED,
        }
    ),
    KnowledgeState.ARCHIVED: frozenset(),  # terminal state
}


def validate_transition(from_state: KnowledgeState, to_state: KnowledgeState) -> None:
    """Raise ValueError if the transition is not permitted by the governance model."""
    allowed = VALID_TRANSITIONS.get(from_state, frozenset())
    if to_state not in allowed:
        allowed_names = sorted(s.value for s in allowed) or ["(none — terminal state)"]
        raise ValueError(
            f"Invalid transition: {from_state} → {to_state}. "
            f"Allowed from {from_state}: {allowed_names}"
        )


def is_candidate_state(state: KnowledgeState) -> bool:
    return state in (
        KnowledgeState.CANDIDATE_LLM,
        KnowledgeState.CANDIDATE_RULE,
        KnowledgeState.CANDIDATE_EXPERT,
    )


def is_terminal_state(state: KnowledgeState) -> bool:
    return not VALID_TRANSITIONS.get(state)
