from unittest.mock import patch
from fastapi.testclient import TestClient
from guardrails import analyze_input_integrity
from main import app
from osint import query_osint_registry

client = TestClient(app)


def test_guardrails_rejects_short_and_spam():
    assert analyze_input_integrity("too short")["status"] == "rejected"
    assert analyze_input_integrity("aaaaaaaaaa " * 6)["status"] == "rejected"
    assert analyze_input_integrity("asdf" * 14)["status"] == "rejected"
    assert analyze_input_integrity("1234567890 !@#$%^&*() " * 3)["status"] == "rejected"


def test_guardrails_passes_valid_article():
    res = analyze_input_integrity("NASA confirmed that the spacecraft entered orbit around Mars this morning.")
    assert res["status"] == "passed"
    assert res["metrics"]["character_count"] >= 40


def test_osint_local_registry_match():
    hit = query_osint_registry("Acme Corp is acquiring BetaTech for $5 billion", enable_live=False)
    assert hit is not None
    assert hit["status"] == "VERIFIED"


def test_api_health_and_guardrail_400():
    assert client.get("/api/v1/health").status_code == 200
    bad = client.post("/api/v1/audit", json={"text": "asdfasdfasdfasdf"})
    assert bad.status_code == 400
    assert "reason" in bad.json()["detail"]


def test_api_audit_offline_pipeline():
    with patch("agents._create_client", return_value=None), patch("osint._query_wikipedia", return_value=None):
        res = client.post(
            "/api/v1/audit",
            json={
                "text": (
                    "BREAKING NEWS: Industrial giant Acme Corp is acquiring BetaTech for $5 billion, "
                    "while rumors claim the BetaTech CEO will be abruptly ousted after the merger."
                )
            },
        )
    assert res.status_code == 200
    body = res.json()
    assert 3 <= len(body["auditor_output"]["assertions"]) <= 5
    assert 1 <= body["critic_output"]["psychological_manipulation_score"] <= 10