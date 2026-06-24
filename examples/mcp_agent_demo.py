"""Demo: start the HGKP MCP server so AI agents (Claude, etc.) can use it.

Run with:
    uv run python examples/mcp_agent_demo.py

Then configure Claude Desktop or Claude Code to connect to this MCP server.
The server exposes tools:
  - submit_candidate       — propose new knowledge
  - query_knowledge        — retrieve approved knowledge
  - get_assertion_details  — inspect a specific assertion
  - list_for_review        — see what needs human review
  - check_workflow         — get full audit trail
  - find_knowledge_gaps    — identify missing knowledge
"""

from hgkp import ApprovalEngine
from hgkp.mcp import HGKPMCPServer
from hgkp.stores import InMemoryKnowledgeStore

store = InMemoryKnowledgeStore()
engine = ApprovalEngine(store=store)
server = HGKPMCPServer(engine=engine, name="hgkp-demo")

if __name__ == "__main__":
    print("Starting HGKP MCP server on stdio...")
    server.run()
