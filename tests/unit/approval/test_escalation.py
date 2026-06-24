from hgkp.approval.escalation import (
    EscalationConfig,
    expert_can_self_approve,
    requires_committee_review,
    requires_senior_reviewer,
)


def test_requires_senior_reviewer():
    cfg = EscalationConfig(low_confidence_threshold=0.7)
    assert requires_senior_reviewer(0.65, cfg)
    assert not requires_senior_reviewer(0.75, cfg)
    assert not requires_senior_reviewer(0.7, cfg)  # boundary: >= is fine


def test_requires_committee_review():
    cfg = EscalationConfig(very_low_confidence_threshold=0.5)
    assert requires_committee_review(0.45, cfg)
    assert not requires_committee_review(0.55, cfg)


def test_expert_can_self_approve_in_trusted_domain():
    cfg = EscalationConfig(trusted_expert_domains=["product", "risk"])
    assert expert_can_self_approve("product", cfg)
    assert expert_can_self_approve("risk", cfg)
    assert not expert_can_self_approve("process", cfg)


def test_expert_cannot_self_approve_in_empty_config():
    cfg = EscalationConfig()
    assert not expert_can_self_approve("product", cfg)
