"""Integration test for the optional FastAPI router."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from hgkp import ApprovalEngine
from hgkp.integrations.fastapi.router import create_router
from hgkp.stores import InMemoryKnowledgeStore


@pytest.fixture
def client():
    store = InMemoryKnowledgeStore()
    engine = ApprovalEngine(store=store)
    app = FastAPI()
    app.include_router(create_router(engine), prefix="/knowledge")
    return TestClient(app)


def test_health_endpoint(client):
    resp = client.get("/knowledge/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_submit_candidate(client):
    payload = {
        "subject": "ProductX",
        "predicate": "has_capability",
        "object_value": "realtime-sync",
        "object_type": "string",
        "domain": "product",
        "ontology_class": "Product.capability",
        "knowledge_store": "INTERNAL",
        "source_uri": "https://example.com/doc",
        "creator_id": "agent:test",
        "confidence_score": 0.85,
        "extraction_method": "llm:claude-sonnet-4-6",
    }
    resp = client.post("/knowledge/assertions", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["subject"] == "ProductX"
    assert data["state"] == "CANDIDATE_LLM"


def test_get_assertion(client):
    payload = {
        "subject": "RiskA",
        "predicate": "likelihood",
        "object_value": "high",
        "object_type": "string",
        "domain": "risk",
        "ontology_class": "Risk",
        "knowledge_store": "INTERNAL",
        "source_uri": "https://example.com",
        "creator_id": "agent:test",
        "confidence_score": 0.9,
        "extraction_method": "rule:v1",
    }
    create_resp = client.post("/knowledge/assertions", json=payload)
    assertion_id = create_resp.json()["id"]

    resp = client.get(f"/knowledge/assertions/{assertion_id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == assertion_id


def test_get_assertion_not_found(client):
    resp = client.get("/knowledge/assertions/nonexistent-id")
    assert resp.status_code == 404


def test_list_assertions(client):
    payload = {
        "subject": "ProductY",
        "predicate": "has_version",
        "object_value": "3.0",
        "object_type": "string",
        "domain": "product",
        "ontology_class": "Product",
        "knowledge_store": "PUBLIC",
        "source_uri": "https://example.com",
        "creator_id": "agent:test",
        "confidence_score": 0.7,
        "extraction_method": "rule:v1",
    }
    client.post("/knowledge/assertions", json=payload)
    resp = client.get("/knowledge/assertions")
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_submit_for_review_and_approve(client):
    payload = {
        "subject": "S",
        "predicate": "p",
        "object_value": "v",
        "object_type": "string",
        "domain": "d",
        "ontology_class": "D.c",
        "knowledge_store": "INTERNAL",
        "source_uri": "https://example.com",
        "creator_id": "agent:test",
        "confidence_score": 0.9,
        "extraction_method": "rule:v1",
    }
    assertion_id = client.post("/knowledge/assertions", json=payload).json()["id"]

    review_resp = client.post(
        f"/knowledge/assertions/{assertion_id}/submit-for-review",
        params={"actor_id": "agent:test"},
    )
    assert review_resp.status_code == 200

    approve_resp = client.post(
        f"/knowledge/assertions/{assertion_id}/approve",
        json={"reviewer_id": "user:alice", "notes": "LGTM"},
    )
    assert approve_resp.status_code == 200
    assert approve_resp.json()["state"] == "APPROVED"


def test_reject(client):
    payload = {
        "subject": "S",
        "predicate": "p",
        "object_value": "wrong",
        "object_type": "string",
        "domain": "d",
        "ontology_class": "D.c",
        "knowledge_store": "INTERNAL",
        "source_uri": "https://example.com",
        "creator_id": "agent:test",
        "confidence_score": 0.6,
        "extraction_method": "llm:test",
    }
    assertion_id = client.post("/knowledge/assertions", json=payload).json()["id"]
    client.post(
        f"/knowledge/assertions/{assertion_id}/submit-for-review",
        params={"actor_id": "agent:test"},
    )
    resp = client.post(
        f"/knowledge/assertions/{assertion_id}/reject",
        json={"reviewer_id": "user:bob", "notes": "Incorrect value"},
    )
    assert resp.status_code == 200
    assert resp.json()["state"] == "REJECTED"


def test_invalid_transition_returns_400(client):
    payload = {
        "subject": "S",
        "predicate": "p",
        "object_value": "v",
        "object_type": "string",
        "domain": "d",
        "ontology_class": "D.c",
        "knowledge_store": "INTERNAL",
        "source_uri": "https://example.com",
        "creator_id": "agent:test",
        "confidence_score": 0.9,
        "extraction_method": "rule:v1",
    }
    assertion_id = client.post("/knowledge/assertions", json=payload).json()["id"]
    # Try to approve without going through UNDER_REVIEW first
    resp = client.post(
        f"/knowledge/assertions/{assertion_id}/approve",
        json={"reviewer_id": "user:alice"},
    )
    assert resp.status_code == 400


def test_get_workflow(client):
    payload = {
        "subject": "S",
        "predicate": "p",
        "object_value": "v",
        "object_type": "string",
        "domain": "d",
        "ontology_class": "D.c",
        "knowledge_store": "INTERNAL",
        "source_uri": "https://example.com",
        "creator_id": "agent:test",
        "confidence_score": 0.9,
        "extraction_method": "rule:v1",
    }
    assertion_id = client.post("/knowledge/assertions", json=payload).json()["id"]
    resp = client.get(f"/knowledge/assertions/{assertion_id}/workflow")
    assert resp.status_code == 200
    assert resp.json()["assertion_id"] == assertion_id


def test_get_workflow_not_found(client):
    resp = client.get("/knowledge/assertions/nonexistent/workflow")
    assert resp.status_code == 404
