"""Offline unit tests for analyzer.analyze_incident with mocked Groq responses."""

import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from member3_ai_agent.analyzer import analyze_incident


def _make_groq_response(content: str) -> SimpleNamespace:
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
    )


def _valid_llm_payload(
    category: str = "Database Failure",
    severity: str = "HIGH",
    memory_used: bool = False,
    relevant_memories: list | None = None,
) -> dict:
    return {
        "category": category,
        "severity": severity,
        "severity_reason": f"Assessed as {severity} based on provided logs and context.",
        "summary": f"{category} detected during automated analysis.",
        "possible_root_causes": ["Connection pool exhaustion", "Database overload"],
        "confirmed_root_causes": [],
        "historical_context": {
            "memory_used": memory_used,
            "relevant_memories": relevant_memories or [],
        },
        "recommended_actions": [
            {
                "action": "Check active database connections",
                "reason": "The connection pool may be exhausted.",
                "priority": "HIGH",
            }
        ],
        "confidence": "MEDIUM",
        "additional_information_needed": ["Recent database metric graphs"],
        "human_approval_required": True,
    }


@pytest.fixture
def configured_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_dummy_key_1234567890")
    monkeypatch.setenv("GROQ_MODEL", "mock-llama-model")


def test_missing_groq_api_key_handled_gracefully(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setenv("GROQ_MODEL", "mock-llama-model")

    result = analyze_incident("ERROR: Database connection timeout")

    assert result["category"] == "Database Failure"
    assert result["human_approval_required"] is True
    assert "error" in result
    assert "GROQ_API_KEY" in result["error"]
    assert result["historical_context"]["memory_used"] is False
    assert len(result["recommended_actions"]) > 0


def test_missing_historical_memories_does_not_block_analysis(configured_env: None) -> None:
    mock_client = MagicMock()
    # Intentionally attempt to return a hallucinated memory; analyzer must strip it.
    hallucinated = _valid_llm_payload(
        category="API Failure",
        severity="HIGH",
        memory_used=True,
        relevant_memories=[{"incident": "Fabricated past incident"}],
    )
    mock_client.chat.completions.create.return_value = _make_groq_response(
        json.dumps(hallucinated)
    )

    with patch("member3_ai_agent.analyzer.Groq", return_value=mock_client):
        result = analyze_incident(
            logs="ERROR: HTTP 500 API failure on /v1/payments",
            memories=None,
            context={"service": "Payment API", "environment": "Production"},
        )

    assert result["category"] == "API Failure"
    assert result["severity"] == "HIGH"
    assert result["historical_context"]["memory_used"] is False
    assert result["historical_context"]["relevant_memories"] == []
    assert result["human_approval_required"] is True


def test_previous_successful_resolution_memory(configured_env: None) -> None:
    memories = [
        {
            "incident": "Database connection failure",
            "resolution": "Connection pool configuration adjusted",
            "outcome": "successful",
        }
    ]
    mock_client = MagicMock()
    payload = _valid_llm_payload(
        category="Database Failure",
        severity="HIGH",
        memory_used=True,
        relevant_memories=memories,
    )
    payload["recommended_actions"].append(
        {
            "action": "Review connection pool configuration adjustment from prior incident",
            "reason": "A similar database failure was previously resolved this way; verify before applying.",
            "priority": "HIGH",
        }
    )
    mock_client.chat.completions.create.return_value = _make_groq_response(
        json.dumps(payload)
    )

    with patch("member3_ai_agent.analyzer.Groq", return_value=mock_client):
        result = analyze_incident(
            logs="Database connection timeout",
            memories=memories,
            context={"service": "Payment API", "environment": "Production"},
        )

    assert result["category"] == "Database Failure"
    assert result["historical_context"]["memory_used"] is True
    assert len(result["historical_context"]["relevant_memories"]) == 1
    assert "error" not in result
    # Verify memories were actually passed into the prompt sent to Groq.
    sent_messages = mock_client.chat.completions.create.call_args.kwargs["messages"]
    assert "Connection pool configuration adjusted" in sent_messages[1]["content"]


def test_previous_unsuccessful_resolution_memory(configured_env: None) -> None:
    memories = [
        {
            "incident": "Database connection timeout",
            "resolution": "Restarted client pod only",
            "outcome": "unsuccessful",
        }
    ]
    mock_client = MagicMock()
    payload = _valid_llm_payload(
        category="Database Failure",
        severity="HIGH",
        memory_used=True,
        relevant_memories=memories,
    )
    payload["recommended_actions"].append(
        {
            "action": "Avoid blindly repeating client pod restart without checking database load",
            "reason": "Previously unsuccessful for a similar timeout.",
            "priority": "HIGH",
        }
    )
    mock_client.chat.completions.create.return_value = _make_groq_response(
        json.dumps(payload)
    )

    with patch("member3_ai_agent.analyzer.Groq", return_value=mock_client):
        result = analyze_incident(
            logs="Database connection timeout",
            memories=memories,
            context={"service": "Order Service", "environment": "Production"},
        )

    assert result["historical_context"]["memory_used"] is True
    sent_messages = mock_client.chat.completions.create.call_args.kwargs["messages"]
    assert "unsuccessful" in sent_messages[1]["content"]
    assert "Restarted client pod only" in sent_messages[1]["content"]


def test_invalid_llm_json_response_handled_gracefully(configured_env: None) -> None:
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = _make_groq_response(
        "Sorry, I cannot return JSON right now."
    )

    with patch("member3_ai_agent.analyzer.Groq", return_value=mock_client):
        result = analyze_incident("ERROR: HTTP 500 API failure")

    assert result["category"] == "API Failure"
    assert "error" in result
    assert "valid JSON" in result["error"]
    assert result["human_approval_required"] is True
    assert len(result["recommended_actions"]) > 0


def test_invalid_llm_schema_response_handled_gracefully(configured_env: None) -> None:
    mock_client = MagicMock()
    invalid_payload = _valid_llm_payload(category="Not A Valid Category")
    mock_client.chat.completions.create.return_value = _make_groq_response(
        json.dumps(invalid_payload)
    )

    with patch("member3_ai_agent.analyzer.Groq", return_value=mock_client):
        result = analyze_incident("ERROR: Authentication failure (401 Unauthorized)")

    assert result["category"] == "Authentication Failure"
    assert "error" in result
    assert "schema validation" in result["error"]


def test_api_error_never_leaks_credentials(configured_env: None) -> None:
    mock_client = MagicMock()
    mock_client.chat.completions.create.side_effect = RuntimeError(
        "Auth error with key gsk_test_dummy_key_1234567890"
    )

    with patch("member3_ai_agent.analyzer.Groq", return_value=mock_client):
        result = analyze_incident("ERROR: Network connection failure")

    assert result["category"] == "Network Failure"
    assert "error" in result
    assert "gsk_test_dummy_key_1234567890" not in result["error"]
    assert "[REDACTED]" in result["error"]


def test_empty_logs_do_not_call_llm(configured_env: None) -> None:
    with patch("member3_ai_agent.analyzer.Groq") as mock_groq:
        result = analyze_incident("   \n  ")
        mock_groq.assert_not_called()

    assert result["category"] == "Unknown Incident"
    assert result["severity"] == "LOW"
    assert "error" in result


def test_multiline_log_analysis_with_mock_llm(configured_env: None) -> None:
    multiline_logs = """
    2026-12-18T21:55:00Z ERROR [api-gateway] Upstream request failed
    2026-12-18T21:55:01Z ERROR HTTP 500 Internal Server Error on GET /checkout
    """
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = _make_groq_response(
        json.dumps(_valid_llm_payload(category="API Failure", severity="HIGH"))
    )

    with patch("member3_ai_agent.analyzer.Groq", return_value=mock_client):
        result = analyze_incident(
            logs=multiline_logs,
            context={"service": "API Gateway", "environment": "Production"},
        )

    assert result["category"] == "API Failure"
    assert result["severity"] == "HIGH"
    assert "error" not in result


def test_all_required_package_exports_available() -> None:
    from member3_ai_agent import (
        analyze_incident as a,
        classify_incident as c,
        detect_severity as s,
        parse_logs as p,
        recommend_solution as r,
    )

    assert callable(a)
    assert callable(c)
    assert callable(s)
    assert callable(r)
    assert callable(p)
