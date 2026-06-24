try:
    import sqlalchemy  # noqa: F401
except ImportError as exc:
    raise ImportError(
        "sqlalchemy is required for this integration. Install with: pip install hgkp[sqlalchemy]"
    ) from exc
