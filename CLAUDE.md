# HGKP — Human-Gated Knowledge Platform

## Project Vision

HGKP is a **Python SDK** that teams import to add human-governed knowledge management to their systems. It enforces the core principle:

> AI may propose. Rules may infer. Experts may contribute. Only approved assertions become trusted knowledge.

The platform has two agentic dimensions:
1. **Agents use HGKP** — AI agents (Claude, LLMs, rules engines) submit candidate knowledge via MCP tools. Humans review and approve via API or UI.
2. **Agents build HGKP** — This repo is developed by Claude Code agents. This file is the primary context document.

## Architecture Pipeline

```
External Sources
    → Evidence (raw documents, databases, expert input)
    → Extraction (LLMExtractor | RuleExtractor | ExpertExtractor)
    → Candidate Knowledge Layer (CANDIDATE_LLM | CANDIDATE_RULE | CANDIDATE_EXPERT)
    → [Human Approval Gate]  ← the core invariant
    → Approved Knowledge Layer (APPROVED)
    → Knowledge Products (KnowledgeRAG | domain queries)
    → Agents & Applications
```

## Quick Start

```bash
uv sync --all-extras    # install all dependencies + dev tools
make test               # run full test suite
make lint               # ruff check
make format             # ruff format
make type-check         # mypy --strict
make check              # lint + format-check + type-check + test
```

## Directory Map

```
src/hgkp/
├── __init__.py          # Public API — re-exports all key symbols
├── domain/              # Pure Python + Pydantic. ZERO I/O. No SQLAlchemy imports allowed here.
│   ├── enums.py         # KnowledgeState, KnowledgeStore, EvidenceType, ApprovalDecision, AuditAction, utcnow()
│   ├── provenance.py    # Provenance — frozen, immutable
│   ├── assertion.py     # KnowledgeAssertion — the core unit of knowledge
│   ├── approval.py      # ApprovalWorkflow, AuditEntry (frozen), ReviewerAssignment
│   └── ontologies/      # Domain entity schemas (Product, Process, EA, Risk)
├── approval/
│   ├── engine.py        # ApprovalEngine — THE ONLY place assertion.state changes
│   ├── state_machine.py # VALID_TRANSITIONS table + validate_transition()
│   ├── escalation.py    # EscalationConfig (confidence thresholds)
│   └── audit.py         # Factory functions for AuditEntry records
├── stores/
│   ├── base.py          # AbstractKnowledgeStore Protocol (runtime_checkable)
│   ├── memory.py        # InMemoryKnowledgeStore — for tests and small deployments
│   └── query.py         # KnowledgeQuery dataclass — filter builder
├── extraction/
│   ├── base.py          # AbstractExtractor Protocol + ExtractionResult
│   ├── rule.py          # RuleExtractor → CANDIDATE_RULE
│   ├── expert.py        # ExpertExtractor → CANDIDATE_EXPERT
│   └── llm.py           # LLMExtractor → CANDIDATE_LLM (requires hgkp[anthropic])
├── mcp/
│   ├── server.py        # HGKPMCPServer — registers all MCP tools on a FastMCP instance
│   └── tools/           # One file per tool group
│       ├── submit.py    # submit_candidate_knowledge()
│       ├── query.py     # query_approved_knowledge(), get_assertion()
│       ├── review.py    # list_pending_review(), get_workflow_status()
│       └── gaps.py      # identify_knowledge_gaps()
└── integrations/
    ├── sqlalchemy/       # hgkp[sqlalchemy] — async SQLAlchemy store
    │   ├── store.py
    │   └── models.py
    └── fastapi/          # hgkp[fastapi] — HTTP approval workflow endpoints
        ├── router.py     # create_router(engine) → APIRouter
        └── schemas.py    # Request/response Pydantic models

tests/
├── conftest.py           # Shared fixtures: store, engine, sample_provenance
├── unit/                 # Pure domain logic — no network, no disk
└── integration/          # Full pipeline with in-memory store
examples/
├── quickstart.py         # Minimal working example
├── mcp_agent_demo.py     # Start the MCP server
└── custom_store.py       # AbstractKnowledgeStore implementation template
```

## Key Abstractions

### KnowledgeState (9 states)

| State | Who creates it | Valid next states |
|---|---|---|
| MISSING | Initial state | CANDIDATE_LLM, CANDIDATE_RULE, CANDIDATE_EXPERT |
| CANDIDATE_LLM | LLMExtractor / AI agent | UNDER_REVIEW, REJECTED |
| CANDIDATE_RULE | RuleExtractor | UNDER_REVIEW, REJECTED |
| CANDIDATE_EXPERT | ExpertExtractor / trusted human | UNDER_REVIEW, APPROVED, REJECTED |
| UNDER_REVIEW | ApprovalEngine | APPROVED, REJECTED |
| APPROVED | Human reviewer only | SUPERSEDED, ARCHIVED |
| REJECTED | Human reviewer | CANDIDATE_EXPERT (for revision) |
| SUPERSEDED | ApprovalEngine | ARCHIVED |
| ARCHIVED | ApprovalEngine | (terminal) |

The full transition table is in `src/hgkp/approval/state_machine.py:VALID_TRANSITIONS`.
**Never bypass it** — always call `ApprovalEngine.transition()` which calls `validate_transition()`.

### KnowledgeAssertion

The core domain object: a subject–predicate–value triple with provenance, state, and lifecycle.

```python
KnowledgeAssertion(
    subject="ProductX",          # entity being described
    predicate="has_capability",  # relationship or property
    object_value="realtime-sync",# value (any type)
    object_type="string",        # type hint for consumers
    domain="product",            # which ontology domain
    ontology_class="Product.capability",
    knowledge_store=KnowledgeStore.INTERNAL,
    state=KnowledgeState.CANDIDATE_LLM,
    provenance=Provenance(...),
)
```

### Provenance

**Frozen** (immutable after creation). Captures full traceability: source, creator, confidence, and review decision. Use `.with_review()` to produce a new Provenance with review fields — never mutate the original.

### ApprovalEngine

The only class that changes assertion state. Inject any `AbstractKnowledgeStore`:

```python
engine = ApprovalEngine(store=InMemoryKnowledgeStore())
assertion = await engine.submit_candidate(...)
await engine.submit_for_review(assertion.id, actor_id="agent:claude")
approved = await engine.approve(assertion.id, reviewer_id="user:alice")
```

### AbstractKnowledgeStore

A `Protocol` (structural typing). Implement all async methods to create a custom store.
Check compliance: `isinstance(my_store, AbstractKnowledgeStore)`.

### HGKPMCPServer

Wraps `FastMCP` and registers all HGKP tools. Start with `server.run()` (stdio).

```python
server = HGKPMCPServer(engine=engine, name="hgkp")
server.run()
```

## Development Conventions

1. **All IDs are ULIDs** — `from python_ulid import ULID; str(ULID())`. 26-char alphanumeric string, lexicographically sortable by creation time.

2. **UTC naive datetimes** — use `utcnow()` from `hgkp.domain.enums`, not `datetime.utcnow()` (deprecated). Stores as naive datetime without timezone info.

3. **`domain/` has zero external imports** — only `pydantic`, `python_ulid`, and stdlib. A mypy error or ImportError here means you've violated the boundary.

4. **ORM models never in API responses** — the FastAPI integration maps domain models to `schemas.py` explicitly. No ORM leakage through the HTTP surface.

5. **Extras-gated optional deps** — if a module requires `hgkp[sqlalchemy]` or similar, guard the import with a clear `ImportError` message at the top of `integrations/*/` `__init__.py`.

6. **`ApprovalEngine._transition()` is the only state mutation** — do not set `assertion.state` directly anywhere else in the codebase.

7. **`AuditEntry` is immutable** — `frozen=True`. Every state change, assignment, and escalation must produce an `AuditEntry`. The audit trail must be append-only.

8. **Type annotations everywhere** — `mypy --strict` is enforced. Use `Any` only when truly needed and add `# noqa: ANN401`.

9. **Async throughout** — all store methods are `async`. All FastAPI path functions are `async`. All MCP tools are `async`.

## Testing Strategy

- **Unit tests** (`tests/unit/`) — pure domain logic. Import only `hgkp.domain.*`, `hgkp.approval.*`, `hgkp.stores.*`, `hgkp.extraction.*`. Use `InMemoryKnowledgeStore`. No network, no disk.
- **Integration tests** (`tests/integration/`) — full pipeline from submission to approved query. Still use `InMemoryKnowledgeStore` — no external services needed.
- **State machine** — `test_state_machine.py` must test every valid AND invalid transition. Do not remove any parametrize cases.
- **Coverage** — minimum 80% enforced in CI (`--cov-fail-under=80`).

Run all tests: `make test`
Run only unit: `make test-unit`

## Environment Variables

See `.env.example`. Key variables:

| Variable | Required | Description |
|---|---|---|
| `ANTHROPIC_API_KEY` | For `LLMExtractor` | Anthropic API key |
| `LOG_LEVEL` | No (default: INFO) | structlog level |
| `ENVIRONMENT` | No (default: development) | development / test / production |

## MCP Tools Reference (for AI agents)

These are the tools available when `HGKPMCPServer` is running:

| Tool | When to use |
|---|---|
| `submit_candidate` | Propose a new piece of knowledge from evidence |
| `query_knowledge` | Retrieve trusted (approved) knowledge to ground a response |
| `get_assertion_details` | Inspect a specific assertion by ID |
| `list_for_review` | Check what's awaiting human review |
| `check_workflow` | Get full audit trail for an assertion |
| `find_knowledge_gaps` | Identify missing knowledge for an entity |

**Important for agents:** Only `APPROVED` assertions are returned by `query_knowledge`. Never treat `CANDIDATE_*` knowledge as authoritative.

## Adding a New Ontology Domain

1. Create `src/hgkp/domain/ontologies/my_domain.py` with entities extending `OntologyClass`
2. Add exports to `src/hgkp/domain/ontologies/__init__.py`
3. Write unit tests in `tests/unit/domain/`
4. Document in `docs/ontologies.md`

## Adding a New MCP Tool

1. Add the async function to an appropriate file in `src/hgkp/mcp/tools/`
2. Register it in `HGKPMCPServer._register_tools()` in `src/hgkp/mcp/server.py`
3. Write a unit test in `tests/unit/mcp/test_mcp_tools.py`
4. Add it to the MCP Tools Reference table above and to `docs/mcp_tools.md`

## Implementing a Custom Store

See `examples/custom_store.py` for the full interface. Implement all 10 async methods.
Use `isinstance(store, AbstractKnowledgeStore)` to verify compliance at startup.

## CI/CD

GitHub Actions (`.github/workflows/ci.yml`):
- **lint** — `ruff check` + `ruff format --check`
- **type-check** — `mypy src/hgkp/`
- **test** — `pytest --cov-fail-under=80`

All jobs run on push to `main`, `develop`, and `claude/**` branches.
