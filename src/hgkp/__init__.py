"""Human-Gated Knowledge Platform — Python SDK.

Quick start:
    from hgkp import ApprovalEngine, KnowledgeState
    from hgkp.stores import InMemoryKnowledgeStore
    from hgkp.mcp import HGKPMCPServer

    store = InMemoryKnowledgeStore()
    engine = ApprovalEngine(store=store)
    server = HGKPMCPServer(engine=engine)
    server.run()
"""

from hgkp.approval.engine import ApprovalEngine
from hgkp.approval.escalation import EscalationConfig
from hgkp.domain.approval import ApprovalWorkflow, AuditEntry, ReviewerAssignment
from hgkp.domain.assertion import KnowledgeAssertion
from hgkp.domain.enums import (
    ApprovalDecision,
    AuditAction,
    EvidenceType,
    KnowledgeState,
    KnowledgeStore,
)
from hgkp.domain.provenance import Provenance
from hgkp.stores.base import AbstractKnowledgeStore
from hgkp.stores.memory import InMemoryKnowledgeStore
from hgkp.stores.query import KnowledgeQuery

__version__ = "0.1.0"

try:
    from hgkp.integrations.sqlalchemy.store import (
        SQLAlchemyKnowledgeStore as SQLAlchemyKnowledgeStore,
    )

    _has_sqlalchemy = True
except ImportError:
    _has_sqlalchemy = False

try:
    from hgkp.rdf.builder import AssertionGraphBuilder as AssertionGraphBuilder
    from hgkp.rdf.namespaces import HGKPNamespaceConfig as HGKPNamespaceConfig
    from hgkp.rdf.namespaces import HGKPNamespaces as HGKPNamespaces

    _has_rdf = True
except ImportError:
    _has_rdf = False

__all__ = [
    "AbstractKnowledgeStore",
    "ApprovalDecision",
    "ApprovalEngine",
    "ApprovalWorkflow",
    "AuditAction",
    "AuditEntry",
    "EscalationConfig",
    "EvidenceType",
    "InMemoryKnowledgeStore",
    "KnowledgeAssertion",
    "KnowledgeQuery",
    "KnowledgeState",
    "KnowledgeStore",
    "Provenance",
    "ReviewerAssignment",
    *(["SQLAlchemyKnowledgeStore"] if _has_sqlalchemy else []),
    *(["AssertionGraphBuilder", "HGKPNamespaceConfig", "HGKPNamespaces"] if _has_rdf else []),
]
