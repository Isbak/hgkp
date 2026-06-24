# Approval Workflow

## State Machine

```
MISSING ──────────────────────────────────────────────────────────────────┐
    │                                                                       │
    ├──→ CANDIDATE_LLM ──→ UNDER_REVIEW ──→ APPROVED ──→ SUPERSEDED ──→ ARCHIVED
    │         └──────────────────→ REJECTED ──→ CANDIDATE_EXPERT ─┘
    ├──→ CANDIDATE_RULE ─→ UNDER_REVIEW
    └──→ CANDIDATE_EXPERT ─→ UNDER_REVIEW
              └──────────────→ APPROVED  (trusted experts in configured domains)
              └──────────────→ REJECTED
```

## Transitions

The `VALID_TRANSITIONS` dict in `src/hgkp/approval/state_machine.py` is the single source of truth. Every call to `ApprovalEngine._transition()` passes through `validate_transition()`, which raises `ValueError` on invalid transitions.

## Escalation

Configured via `EscalationConfig`:

| Confidence | Policy |
|---|---|
| ≥ 0.70 | Standard review |
| < 0.70 | Requires senior reviewer (`is_senior=True`) |
| < 0.50 | Requires committee review (escalation_level ≥ 1) |

Domains in `EscalationConfig.trusted_expert_domains` allow `CANDIDATE_EXPERT → APPROVED` directly.

## Audit Trail

Every action produces an immutable `AuditEntry` (`frozen=True`). Actions:
- `SUBMIT` — initial submission
- `TRANSITION` — state change (includes from/to state)
- `ASSIGN_REVIEWER` — reviewer assigned
- `ESCALATE` — escalation level incremented
- `COMMENT` — (future) inline comments

Audit entries are ordered by ULID (creation time). Retrieve with:
```python
trail = await engine.get_audit_trail(assertion_id)
```

## Human Review API (FastAPI integration)

Mount the router in your FastAPI app:

```python
from fastapi import FastAPI
from hgkp.integrations.fastapi.router import create_router

app = FastAPI()
app.include_router(create_router(engine), prefix="/knowledge")
```

Endpoints:
- `POST /knowledge/assertions` — submit candidate
- `GET /knowledge/assertions` — list with filters
- `GET /knowledge/assertions/{id}` — get assertion
- `POST /knowledge/assertions/{id}/submit-for-review`
- `POST /knowledge/assertions/{id}/approve`
- `POST /knowledge/assertions/{id}/reject`
- `GET /knowledge/assertions/{id}/workflow`
- `GET /knowledge/health`
