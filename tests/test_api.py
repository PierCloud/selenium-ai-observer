from fastapi.testclient import TestClient
from pathlib import Path

from app.api import create_app


def test_health_returns_service_status(monkeypatch, tmp_path):
    monkeypatch.setenv("AI_OBSERVER_RUNS_DIR", str(tmp_path))
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["app"] == "qa-ai-sidecar"
    assert payload["llm_provider"] == "deterministic"
    assert payload["runs_dir"] == str(tmp_path)


def test_agent_dry_run_does_not_require_provider_keys(monkeypatch):
    monkeypatch.delenv("BROWSER_USE_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    client = TestClient(create_app())

    response = client.post(
        "/agent/run",
        json={
            "task": "Open the checkout page and explain what is visible",
            "dry_run": True,
            "max_steps": 3,
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "dry-run"
    assert payload["provider"] == "none"


def test_store_test_event_writes_artifact(monkeypatch, tmp_path):
    monkeypatch.setenv("AI_OBSERVER_RUNS_DIR", str(tmp_path))
    client = TestClient(create_app())

    response = client.post(
        "/observe/test-event",
        json={
            "test_name": "CheckoutTest.shouldCompleteCheckout",
            "step_name": "Verify summary",
            "exception": "AssertionError: expected total 42.00",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "stored"
    assert Path(payload["artifact_path"]).exists()
    assert len(list(tmp_path.glob("*.json"))) == 1


def test_diagnose_detects_network_and_assertion_failure():
    client = TestClient(create_app())

    response = client.post(
        "/observe/diagnose",
        json={
            "observation": {
                "test_name": "CheckoutTest",
                "step_name": "Verify summary",
                "url": "https://app.test/checkout",
                "exception": "AssertionError: expected total 42.00",
                "network_errors": ["GET /api/cart-summary 500"],
            }
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert payload["severity"] == "high"
    assert any("Network errors" in item for item in payload["probable_causes"])
    assert any("functional assertion" in item for item in payload["probable_causes"])


def test_diagnose_ai_falls_back_when_ollama_is_unavailable(monkeypatch):
    monkeypatch.setenv("AI_OBSERVER_LLM_PROVIDER", "ollama")
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:9")
    client = TestClient(create_app())

    response = client.post(
        "/observe/diagnose-ai",
        json={
            "observation": {
                "test_name": "LoginTest",
                "exception": "NoSuchElementException: login button",
            }
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["provider"] == "deterministic-fallback"
    assert payload["severity"] == "high"


def test_exploratory_run_dry_run_builds_task(monkeypatch):
    monkeypatch.setenv("APP_BASE_URL", "https://app.test")
    client = TestClient(create_app())

    response = client.post(
        "/ragger/exploratory/run",
        json={
            "case_id": "RAG-001",
            "title": "Checkout smoke",
            "natural_language_test": "User can complete checkout with one product.",
            "acceptance_criteria": ["Checkout confirmation is visible"],
            "dry_run": True,
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "dry-run"
    assert "User can complete checkout" in payload["final_result"]
