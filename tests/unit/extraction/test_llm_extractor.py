"""Unit tests for LLMExtractor using mocked Anthropic client."""

from __future__ import annotations

import json
import sys
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from hgkp.domain.enums import KnowledgeState
from hgkp.extraction.base import ExtractionResult
from hgkp.extraction.llm import LLMExtractor


def _make_response(text: str) -> MagicMock:
    block = MagicMock()
    block.text = text
    response = MagicMock()
    response.content = [block]
    return response


def _make_empty_response() -> MagicMock:
    response = MagicMock()
    response.content = []
    return response


def _make_extractor_with_mock() -> tuple[LLMExtractor, AsyncMock]:
    """Create a real LLMExtractor (anthropic is installed) then swap out the client."""
    extractor = LLMExtractor(model="claude-test", max_tokens=100)
    mock_create = AsyncMock()
    extractor._client = MagicMock()  # type: ignore[assignment]
    extractor._client.messages.create = mock_create
    return extractor, mock_create


async def test_extract_valid_json() -> None:
    extractor, mock_create = _make_extractor_with_mock()
    payload: list[dict[str, Any]] = [
        {
            "subject": "ProductX",
            "predicate": "has_capability",
            "object_value": "realtime-sync",
            "object_type": "string",
            "confidence": 0.9,
        },
    ]
    mock_create.return_value = _make_response(json.dumps(payload))

    results = await extractor.extract("some text", {"domain": "product"})

    assert len(results) == 1
    assert isinstance(results[0], ExtractionResult)
    assert results[0].subject == "ProductX"
    assert results[0].predicate == "has_capability"
    assert results[0].object_value == "realtime-sync"
    assert results[0].confidence == 0.9


async def test_extract_invalid_json_returns_empty() -> None:
    extractor, mock_create = _make_extractor_with_mock()
    mock_create.return_value = _make_response("This is not JSON at all.")

    results = await extractor.extract("some text", {})
    assert results == []


async def test_extract_empty_response_returns_empty() -> None:
    extractor, mock_create = _make_extractor_with_mock()
    mock_create.return_value = _make_empty_response()

    results = await extractor.extract("some text", {})
    assert results == []


async def test_extract_skips_malformed_items() -> None:
    extractor, mock_create = _make_extractor_with_mock()
    payload: list[Any] = [
        {"subject": "Good", "predicate": "p", "object_value": "v"},  # valid
        {"broken": "no required fields"},                             # missing subject/predicate
        {"subject": "Also Good", "predicate": "q", "object_value": 42},  # valid
    ]
    mock_create.return_value = _make_response(json.dumps(payload))

    results = await extractor.extract("text", {})
    assert len(results) == 2
    assert results[0].subject == "Good"
    assert results[1].subject == "Also Good"


def test_candidate_state_is_llm() -> None:
    assert LLMExtractor.candidate_state == KnowledgeState.CANDIDATE_LLM


def test_import_error_without_anthropic() -> None:
    # Remove anthropic from sys.modules so the internal import fails
    original = sys.modules.pop("anthropic", None)
    try:
        with (
            patch.dict(sys.modules, {"anthropic": None}),  # type: ignore[dict-item]
            pytest.raises(ImportError, match="anthropic is required"),
        ):
            LLMExtractor()
    finally:
        if original is not None:
            sys.modules["anthropic"] = original


async def test_extract_domain_appears_in_prompt() -> None:
    extractor, mock_create = _make_extractor_with_mock()
    mock_create.return_value = _make_response("[]")

    await extractor.extract("text", {"domain": "risk"})

    mock_create.assert_called_once()
    call_kwargs = mock_create.call_args
    messages: list[dict[str, str]] = call_kwargs.kwargs.get("messages") or []
    user_content = messages[0]["content"]
    assert "risk" in user_content
