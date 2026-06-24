# Human-Gated Knowledge Platform (HGKP)

> AI may propose. Rules may infer. Experts may contribute. Only approved assertions become trusted knowledge.

HGKP is a Python SDK for adding **human-governed knowledge management** to your systems. AI agents can propose candidate knowledge; it only becomes trusted after a human approves it.

## Install

```bash
pip install hgkp                      # core SDK + MCP server
pip install hgkp[anthropic]           # + LLM extraction via Claude
pip install hgkp[sqlalchemy]          # + async PostgreSQL/SQLite store
pip install hgkp[fastapi]             # + HTTP approval workflow endpoints
pip install hgkp[all]                 # everything
```

## Quick Start

```python
import asyncio
from hgkp import ApprovalEngine, EvidenceType, KnowledgeState, KnowledgeStore, Provenance
from hgkp.stores import InMemoryKnowledgeStore

async def main():
    store = InMemoryKnowledgeStore()
    engine = ApprovalEngine(store=store)

    # AI agent proposes knowledge
    provenance = Provenance(
        source_uri="https://confluence.example.com/productx",
        source_type=EvidenceType.DOCUMENT,
        creator_id="agent:my-llm",
        confidence_score=0.87,
        extraction_method="llm:claude-sonnet-4-6",
    )
    assertion = await engine.submit_candidate(
        subject="ProductX", predicate="has_capability",
        object_value="real-time-sync", object_type="string",
        domain="product", ontology_class="Product.capability",
        knowledge_store=KnowledgeStore.INTERNAL,
        provenance=provenance,
        candidate_state=KnowledgeState.CANDIDATE_LLM,
    )

    # Human reviews and approves
    await engine.submit_for_review(assertion.id, actor_id="agent:my-llm")
    approved = await engine.approve(assertion.id, reviewer_id="user:alice@example.com")
    print(f"Trusted: {approved.subject} → {approved.predicate} = {approved.object_value}")

asyncio.run(main())
```

## MCP Server (for AI agents)

```python
from hgkp import ApprovalEngine
from hgkp.mcp import HGKPMCPServer
from hgkp.stores import InMemoryKnowledgeStore

engine = ApprovalEngine(store=InMemoryKnowledgeStore())
server = HGKPMCPServer(engine=engine)
server.run()  # starts on stdio — connect from Claude Desktop or Claude Code
```

Available MCP tools: `submit_candidate`, `query_knowledge`, `get_assertion_details`, `list_for_review`, `check_workflow`, `find_knowledge_gaps`.

## Knowledge States

```
MISSING → CANDIDATE_LLM / CANDIDATE_RULE / CANDIDATE_EXPERT
       → UNDER_REVIEW → APPROVED → SUPERSEDED → ARCHIVED
                      ↘ REJECTED → CANDIDATE_EXPERT (revision)
```

## Architecture

See [docs/architecture.md](docs/architecture.md) and [CLAUDE.md](CLAUDE.md) for full documentation.

## License

MIT — see [LICENSE](LICENSE).
