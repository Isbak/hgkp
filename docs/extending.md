# Extending HGKP

## Custom Knowledge Store

Implement `AbstractKnowledgeStore` (10 async methods). See `examples/custom_store.py`.

```python
from hgkp.stores.base import AbstractKnowledgeStore

class MyRedisStore:
    async def save_assertion(self, assertion): ...
    async def get_assertion(self, assertion_id): ...
    # ... implement all 10 methods

assert isinstance(MyRedisStore(), AbstractKnowledgeStore)
```

## Custom Extractor

Implement the `AbstractExtractor` protocol:

```python
from hgkp.extraction.base import AbstractExtractor, ExtractionResult
from hgkp.domain.enums import KnowledgeState

class MyExtractor:
    candidate_state = KnowledgeState.CANDIDATE_RULE

    async def extract(self, source: str, context: dict) -> list[ExtractionResult]:
        # Parse source, return results
        return [ExtractionResult(subject=..., predicate=..., ...)]
```

## Custom MCP Tool

1. Add async function to `src/hgkp/mcp/tools/my_tools.py`
2. Register in `HGKPMCPServer._register_tools()`:

```python
@mcp.tool()
async def my_tool(param: str) -> dict:
    """Tool docstring shown to agents."""
    return await my_function(engine=engine, param=param)
```

3. Write test in `tests/unit/mcp/test_mcp_tools.py`
4. Document in `docs/mcp_tools.md`

## Plugging in FastAPI

```python
from fastapi import FastAPI
from hgkp import ApprovalEngine
from hgkp.integrations.fastapi.router import create_router
from hgkp.stores import InMemoryKnowledgeStore

app = FastAPI()
engine = ApprovalEngine(store=InMemoryKnowledgeStore())
app.include_router(create_router(engine), prefix="/knowledge")
```

## Plugging in SQLAlchemy (hgkp[sqlalchemy])

The `SQLAlchemyKnowledgeStore` is the production-ready store.
See `src/hgkp/integrations/sqlalchemy/store.py` for the implementation.

```python
from hgkp.integrations.sqlalchemy.store import SQLAlchemyKnowledgeStore
store = SQLAlchemyKnowledgeStore(database_url="postgresql+asyncpg://...")
engine = ApprovalEngine(store=store)
```
