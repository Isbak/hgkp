from __future__ import annotations

from typing import Any

from fastmcp import FastMCP

from hgkp.approval.engine import ApprovalEngine
from hgkp.mcp.tools.gaps import identify_knowledge_gaps
from hgkp.mcp.tools.query import get_assertion, query_approved_knowledge
from hgkp.mcp.tools.review import get_workflow_status, list_pending_review
from hgkp.mcp.tools.submit import submit_candidate_knowledge


class HGKPMCPServer:
    """MCP server that exposes HGKP tools to AI agents.

    Usage:
        store = InMemoryKnowledgeStore()
        engine = ApprovalEngine(store=store)
        server = HGKPMCPServer(engine=engine)
        server.run()  # starts on stdio

    All tools enforce the governance model — agents can only submit candidates,
    never write directly to approved knowledge.
    """

    def __init__(self, engine: ApprovalEngine, name: str = "hgkp") -> None:
        self._engine = engine
        self._mcp = FastMCP(name)
        self._register_tools()
        self._register_rdf_tool()

    def _register_tools(self) -> None:
        engine = self._engine
        mcp = self._mcp

        @mcp.tool()
        async def submit_candidate(
            subject: str,
            predicate: str,
            object_value: str,
            object_type: str,
            domain: str,
            ontology_class: str,
            knowledge_store: str,
            source_uri: str,
            creator_id: str,
            confidence_score: float,
            extraction_method: str,
            evidence_references: list[str] | None = None,
        ) -> dict[str, Any]:
            """Submit a candidate knowledge assertion for human review.

            Use this when you want to propose a new piece of knowledge.
            The assertion will NOT be trusted until a human approves it.
            """
            return await submit_candidate_knowledge(
                engine=engine,
                subject=subject,
                predicate=predicate,
                object_value=object_value,
                object_type=object_type,
                domain=domain,
                ontology_class=ontology_class,
                knowledge_store=knowledge_store,
                source_uri=source_uri,
                creator_id=creator_id,
                confidence_score=confidence_score,
                extraction_method=extraction_method,
                evidence_references=evidence_references,
            )

        @mcp.tool()
        async def query_knowledge(
            domain: str | None = None,
            subject: str | None = None,
            predicate: str | None = None,
            limit: int = 20,
        ) -> dict[str, Any]:
            """Query approved (trusted) knowledge assertions.

            Only human-approved knowledge is returned. Use this to ground your
            responses in verified organizational knowledge.
            """
            return await query_approved_knowledge(
                engine=engine,
                domain=domain,
                subject=subject,
                predicate=predicate,
                limit=limit,
            )

        @mcp.tool()
        async def get_assertion_details(assertion_id: str) -> dict[str, Any]:
            """Get full details of an assertion including its approval state and provenance."""
            return await get_assertion(engine=engine, assertion_id=assertion_id)

        @mcp.tool()
        async def list_for_review(domain: str | None = None) -> dict[str, Any]:
            """List assertions currently awaiting human review."""
            return await list_pending_review(engine=engine, domain=domain)

        @mcp.tool()
        async def check_workflow(assertion_id: str) -> dict[str, Any]:
            """Check the approval workflow status and full audit trail for an assertion."""
            return await get_workflow_status(engine=engine, assertion_id=assertion_id)

        @mcp.tool()
        async def find_knowledge_gaps(
            domain: str,
            subject: str,
            expected_predicates: list[str],
        ) -> dict[str, Any]:
            """Identify which expected attributes are missing or unapproved for a subject."""
            return await identify_knowledge_gaps(
                engine=engine,
                domain=domain,
                subject=subject,
                expected_predicates=expected_predicates,
            )

    def _register_rdf_tool(self) -> None:
        """Conditionally register export_knowledge_graph if hgkp[rdf] is installed."""
        try:
            from hgkp.rdf.tools import export_as_knowledge_graph as _export_fn
        except ImportError:
            return

        engine = self._engine
        mcp = self._mcp

        @mcp.tool()
        async def export_knowledge_graph(
            domain: str | None = None,
            state_filter: str = "APPROVED",
            rdf_format: str = "turtle",
            include_provenance: bool = True,
            base_uri: str = "https://hgkp.io/",
            limit: int = 500,
        ) -> dict[str, Any]:
            """Export knowledge assertions as a serialized RDF graph.

            Requires hgkp[rdf]. Supported formats: turtle, trig, n-triples,
            n-quads, json-ld, n3. Only APPROVED assertions are exported by default.
            """
            return await _export_fn(
                engine=engine,
                domain=domain,
                state_filter=state_filter,
                rdf_format=rdf_format,
                include_provenance=include_provenance,
                base_uri=base_uri,
                limit=limit,
            )

    def run(self) -> None:
        """Start the MCP server on stdio (default for Claude Desktop / Claude Code)."""
        self._mcp.run()
