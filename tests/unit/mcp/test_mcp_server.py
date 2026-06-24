"""Tests that HGKPMCPServer initialises correctly and registers all tools."""

from hgkp import ApprovalEngine
from hgkp.mcp import HGKPMCPServer
from hgkp.stores import InMemoryKnowledgeStore


def test_server_creates_without_error():
    engine = ApprovalEngine(store=InMemoryKnowledgeStore())
    server = HGKPMCPServer(engine=engine, name="test-hgkp")
    assert server is not None


def test_server_exposes_mcp_instance():
    engine = ApprovalEngine(store=InMemoryKnowledgeStore())
    server = HGKPMCPServer(engine=engine)
    assert server._mcp is not None


def test_server_registers_expected_tools():
    import asyncio

    engine = ApprovalEngine(store=InMemoryKnowledgeStore())
    server = HGKPMCPServer(engine=engine)

    tool_names = {t.name for t in asyncio.run(server._mcp.list_tools())}
    expected = {
        "submit_candidate",
        "query_knowledge",
        "get_assertion_details",
        "list_for_review",
        "check_workflow",
        "find_knowledge_gaps",
    }
    assert expected.issubset(tool_names), f"Missing tools: {expected - tool_names}"
