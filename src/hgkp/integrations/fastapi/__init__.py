try:
    import fastapi  # noqa: F401
except ImportError as exc:
    raise ImportError(
        "fastapi is required for this integration. Install with: pip install hgkp[fastapi]"
    ) from exc
