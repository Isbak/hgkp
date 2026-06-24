"""Development server entry point. Not for production use.

Run with:
    uvicorn hgkp.integrations.fastapi.app:app --reload
"""

from fastapi import FastAPI

from hgkp.approval.engine import ApprovalEngine
from hgkp.integrations.fastapi.router import create_router
from hgkp.stores.memory import InMemoryKnowledgeStore

_store = InMemoryKnowledgeStore()
_engine = ApprovalEngine(store=_store)

app = FastAPI(title="HGKP Development Server", version="0.1.0")
app.include_router(create_router(_engine), prefix="/knowledge")
