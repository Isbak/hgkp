try:
    import sqlalchemy  # noqa: F401

    from hgkp.integrations.sqlalchemy.models import Base
    from hgkp.integrations.sqlalchemy.store import SQLAlchemyKnowledgeStore

    __all__ = ["Base", "SQLAlchemyKnowledgeStore"]
except ImportError as exc:
    raise ImportError(
        "sqlalchemy is required for this integration. Install with: pip install hgkp[sqlalchemy]"
    ) from exc
