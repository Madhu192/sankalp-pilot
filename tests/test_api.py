"""The API answers without a model when we swap in a fake. No key, no cost."""
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

import agent.graph as g
from app import app


class FakeLLM:
    """Asks for one tool call, then answers. Enough to test the wiring."""

    def __init__(self):
        self.calls = 0

    def bind_tools(self, tools):
        return self

    def invoke(self, messages):
        self.calls += 1
        if self.calls == 1:
            return AIMessage(content="", tool_calls=[{"name": "lookup_batch", "args": {"batch_no": "K2300101"}, "id": "t1"}])
        return AIMessage(content="Batch K2300101 expires on 30-09-2025.")


def test_ask_runs_the_tool_loop(monkeypatch):
    fake = FakeLLM()
    monkeypatch.setattr(g, "get_llm", lambda: fake)
    r = TestClient(app).post("/api/ask", json={"question": "When does K2300101 expire?"})
    assert r.status_code == 200
    body = r.json()
    assert "30-09-2025" in body["evidence"][0]
    assert body["model_calls"] == 2


def test_health():
    assert TestClient(app).get("/api/health").json()["ok"] is True


def test_validate_real_claim_endpoint():
    r = TestClient(app).post("/api/validate-claim", json={"claim_no": "CLM-2607-02627"})
    assert r.status_code == 200
    body = r.json()
    assert body["outcome"] in {"PASS", "REVIEW", "REJECT", "NEEDS_PERSON"}
    assert body["claim_no"] == "CLM-2607-02627"


def test_validate_unknown_claim_endpoint():
    r = TestClient(app).post("/api/validate-claim", json={"claim_no": "ZZZ"})
    assert r.status_code == 200
    assert r.json()["outcome"] == "NEEDS_PERSON"


def test_validate_claim_requires_nonempty_input():
    r = TestClient(app).post("/api/validate-claim", json={"claim_no": ""})
    assert r.status_code == 400


def test_expiry_risk_endpoint():
    r = TestClient(app).post("/api/expiry-risk", json={"cnf_code": "", "limit": 5})
    assert r.status_code == 200
    body = r.json()
    assert body["snapshot_date"] == "2026-09-30"
    assert body["human_action_owner"] == "Head of Supply Chain"


def test_expiry_risk_cnf_filter_endpoint():
    r = TestClient(app).post("/api/expiry-risk", json={"cnf_code": "CF-N02", "limit": 5})
    assert r.status_code == 200
    assert all(item["cnf_code"] == "CF-N02" for item in r.json()["items"])


def test_territory_allocation_endpoint():
    r = TestClient(app).post("/api/territory-allocation", json={"cnf_code": "", "limit": 5})
    assert r.status_code == 200
    body = r.json()
    assert body["snapshot_date"] == "2026-09-30"
    assert body["human_action_owner"] == "Demand Planning and Supply Chain"


def test_territory_allocation_filter_endpoint():
    r = TestClient(app).post("/api/territory-allocation", json={"cnf_code": "CF-N02", "limit": 5})
    assert r.status_code == 200
    assert all(item["cnf_code"] == "CF-N02" for item in r.json()["items"])


def test_territory_allocation_endpoint_supports_pagination():
    client = TestClient(app)
    first = client.post("/api/territory-allocation", json={"limit": 10, "offset": 0}).json()
    second = client.post("/api/territory-allocation", json={"limit": 10, "offset": 10}).json()

    assert first["item_count"] == second["item_count"]
    assert first["offset"] == 0
    assert second["offset"] == 10
    assert first["has_more"] is True
    first_keys = {(item["cnf_code"], item["sku_code"]) for item in first["items"]}
    second_keys = {(item["cnf_code"], item["sku_code"]) for item in second["items"]}
    assert first_keys.isdisjoint(second_keys)
