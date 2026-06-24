# Architecture

## Pipeline

```mermaid
graph LR
    EXT[External Sources] --> EV[Evidence Layer]
    EV --> KE[Knowledge Extraction]
    KE --> CL[CANDIDATE_LLM]
    KE --> CR[CANDIDATE_RULE]
    KE --> CE[CANDIDATE_EXPERT]
    CL --> UR[UNDER_REVIEW]
    CR --> UR
    CE --> UR
    CE --> AP[APPROVED]
    UR --> AP
    UR --> RJ[REJECTED]
    AP --> KP[Knowledge Products]
    KP --> RAG[KnowledgeRAG]
    RAG --> AG[Agents & Applications]
```

## Core Layers

### Evidence Layer
Raw information from documents, databases, web, or expert input. Not yet structured as assertions.

### Extraction Layer
Transforms evidence into candidate assertions:
- `LLMExtractor` → `CANDIDATE_LLM` (confidence ~0.6–0.85)
- `RuleExtractor` → `CANDIDATE_RULE` (confidence ~0.85–0.95)
- `ExpertExtractor` → `CANDIDATE_EXPERT` (confidence ~0.90–0.99)

### Human Approval Gate
The mandatory human checkpoint. `ApprovalEngine` enforces state transitions via `VALID_TRANSITIONS`. No code path can bypass `validate_transition()`.

### Approved Knowledge Layer
Only `APPROVED` assertions. These are the authoritative source for:
- `query_knowledge` MCP tool
- KnowledgeRAG retrieval
- Domain knowledge products

### MCP Interface
`HGKPMCPServer` exposes the knowledge system to AI agents via the Model Context Protocol. Agents can propose knowledge but never write to the approved layer directly.

## Component Map

```
AbstractKnowledgeStore (Protocol)
        ↑ implemented by
InMemoryKnowledgeStore          (default, testing)
SQLAlchemyKnowledgeStore        (hgkp[sqlalchemy])

ApprovalEngine
    depends on → AbstractKnowledgeStore
    depends on → EscalationConfig
    enforces  → VALID_TRANSITIONS (state_machine.py)
    writes    → AuditEntry (immutable)

HGKPMCPServer
    depends on → ApprovalEngine
    wraps      → FastMCP
    exposes    → 6 MCP tools

FastAPI Router (optional)
    depends on → ApprovalEngine
    exposes    → HTTP endpoints for human review UIs
```
