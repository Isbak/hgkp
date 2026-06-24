import pytest

from hgkp.approval.state_machine import (
    VALID_TRANSITIONS,
    is_candidate_state,
    is_terminal_state,
    validate_transition,
)
from hgkp.domain.enums import KnowledgeState

# All valid transitions, parameterised
_VALID_CASES = [
    (KnowledgeState.MISSING, KnowledgeState.CANDIDATE_LLM),
    (KnowledgeState.MISSING, KnowledgeState.CANDIDATE_RULE),
    (KnowledgeState.MISSING, KnowledgeState.CANDIDATE_EXPERT),
    (KnowledgeState.CANDIDATE_LLM, KnowledgeState.UNDER_REVIEW),
    (KnowledgeState.CANDIDATE_LLM, KnowledgeState.REJECTED),
    (KnowledgeState.CANDIDATE_RULE, KnowledgeState.UNDER_REVIEW),
    (KnowledgeState.CANDIDATE_RULE, KnowledgeState.REJECTED),
    (KnowledgeState.CANDIDATE_EXPERT, KnowledgeState.UNDER_REVIEW),
    (KnowledgeState.CANDIDATE_EXPERT, KnowledgeState.APPROVED),
    (KnowledgeState.CANDIDATE_EXPERT, KnowledgeState.REJECTED),
    (KnowledgeState.UNDER_REVIEW, KnowledgeState.APPROVED),
    (KnowledgeState.UNDER_REVIEW, KnowledgeState.REJECTED),
    (KnowledgeState.APPROVED, KnowledgeState.SUPERSEDED),
    (KnowledgeState.APPROVED, KnowledgeState.ARCHIVED),
    (KnowledgeState.REJECTED, KnowledgeState.CANDIDATE_EXPERT),
    (KnowledgeState.SUPERSEDED, KnowledgeState.ARCHIVED),
]

# A sample of invalid transitions that must be blocked
_INVALID_CASES = [
    (KnowledgeState.MISSING, KnowledgeState.APPROVED),
    (KnowledgeState.MISSING, KnowledgeState.UNDER_REVIEW),
    (KnowledgeState.CANDIDATE_LLM, KnowledgeState.APPROVED),  # must go through UNDER_REVIEW
    (KnowledgeState.CANDIDATE_LLM, KnowledgeState.MISSING),
    (KnowledgeState.UNDER_REVIEW, KnowledgeState.CANDIDATE_LLM),
    (KnowledgeState.APPROVED, KnowledgeState.CANDIDATE_LLM),
    (KnowledgeState.APPROVED, KnowledgeState.REJECTED),
    (KnowledgeState.ARCHIVED, KnowledgeState.APPROVED),  # terminal — no exits
    (KnowledgeState.ARCHIVED, KnowledgeState.MISSING),
    (KnowledgeState.SUPERSEDED, KnowledgeState.APPROVED),
]


@pytest.mark.parametrize("from_state,to_state", _VALID_CASES)
def test_valid_transitions_pass(from_state, to_state):
    validate_transition(from_state, to_state)  # must not raise


@pytest.mark.parametrize("from_state,to_state", _INVALID_CASES)
def test_invalid_transitions_raise(from_state, to_state):
    with pytest.raises(ValueError, match="Invalid transition"):
        validate_transition(from_state, to_state)


def test_all_states_have_entries_in_transition_table():
    for state in KnowledgeState:
        assert state in VALID_TRANSITIONS, f"{state} missing from VALID_TRANSITIONS"


def test_archived_is_terminal():
    assert is_terminal_state(KnowledgeState.ARCHIVED)
    assert not VALID_TRANSITIONS[KnowledgeState.ARCHIVED]


def test_candidate_states():
    assert is_candidate_state(KnowledgeState.CANDIDATE_LLM)
    assert is_candidate_state(KnowledgeState.CANDIDATE_RULE)
    assert is_candidate_state(KnowledgeState.CANDIDATE_EXPERT)
    assert not is_candidate_state(KnowledgeState.APPROVED)
    assert not is_candidate_state(KnowledgeState.MISSING)


def test_non_terminal_states_have_successors():
    terminal = {KnowledgeState.ARCHIVED}
    for state in KnowledgeState:
        if state not in terminal:
            assert VALID_TRANSITIONS[state], f"{state} has no successors but is not terminal"
