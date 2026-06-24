# MCP Tools Reference

Tools exposed by `HGKPMCPServer` to AI agents via the Model Context Protocol.

## submit_candidate

Propose a new knowledge assertion. Creates a `CANDIDATE_LLM` assertion pending human review.

**Inputs:**
- `subject` (str) — the entity being described
- `predicate` (str) — the relationship or property
- `object_value` (str) — the value
- `object_type` (str) — value type: `"string"`, `"float"`, `"integer"`, `"boolean"`, `"json"`
- `domain` (str) — ontology domain: `"product"`, `"risk"`, `"process"`, `"enterprise_arch"`
- `ontology_class` (str) — e.g., `"Product.capability"`, `"Risk"`
- `knowledge_store` (str) — `"PUBLIC"`, `"INTERNAL"`, `"RESTRICTED"`, `"DOMAIN"`
- `source_uri` (str) — where the evidence came from
- `creator_id` (str) — agent or user identifier
- `confidence_score` (float) — between 0.0 and 1.0
- `extraction_method` (str) — e.g., `"llm:claude-sonnet-4-6"`, `"rule:product-v1"`
- `evidence_references` (list[str], optional) — IDs of source evidence chunks

**Returns:** `{ assertion_id, state, subject, predicate, object_value, confidence_score, message }`

## query_knowledge

Retrieve **approved** (trusted) knowledge. Only `APPROVED` assertions are returned.

**Inputs:**
- `domain` (str, optional) — filter by ontology domain
- `subject` (str, optional) — filter by subject entity
- `predicate` (str, optional) — filter by predicate
- `limit` (int, default 20) — max results

**Returns:** `{ count, assertions: [...] }`

## get_assertion_details

Inspect a specific assertion by ID, including its state and provenance.

**Inputs:**
- `assertion_id` (str)

**Returns:** Full assertion object with provenance details.

## list_for_review

List assertions currently in `UNDER_REVIEW` state awaiting human attention.

**Inputs:**
- `domain` (str, optional) — filter by domain

**Returns:** `{ count, pending: [...] }` — each item includes confidence score, extraction method, and escalation level.

## check_workflow

Get the complete approval workflow status and audit trail for an assertion.

**Inputs:**
- `assertion_id` (str)

**Returns:** Workflow state, reviewer assignments, decision, and full chronological audit trail.

## find_knowledge_gaps

Compare expected predicates against what is already approved for a subject.

**Inputs:**
- `domain` (str)
- `subject` (str)
- `expected_predicates` (list[str]) — the complete set of attributes you expect this entity to have

**Returns:** `{ missing, coverage_pct, gaps: [{ predicate, status }] }` where status is `"approved"`, `"candidate_pending_review"`, or `"missing"`.

## Agent Guidance

- **Never treat `CANDIDATE_*` knowledge as authoritative** — only `APPROVED` assertions are verified.
- Use `find_knowledge_gaps` before `submit_candidate` to avoid duplicate proposals.
- Use `check_workflow` after submitting to track review progress.
- Confidence scores: aim for ≥ 0.80 for LLM extractions. Below 0.70 triggers senior reviewer requirement.
