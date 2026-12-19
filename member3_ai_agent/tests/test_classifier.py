"""Unit tests for classifier.classify_incident."""

import json
from types import SimpleNamespace
from unittest.mock import MagicMock

from member3_ai_agent.classifier import classify_incident


def test_database_connection_timeout() -> None:
    result = classify_incident("ERROR: Database connection timeout after 30s")
    assert result["category"] == "Database Failure"
    assert result["explanation"]


def test_http_500_api_failure() -> None:
    result = classify_incident("GET /api/v1/orders returned HTTP 500 API failure")
    assert result["category"] == "API Failure"


def test_cpu_utilization_98_percent() -> None:
    result = classify_incident("WARNING: Host prod-web-02 CPU utilization at 98%")
    assert result["category"] == "Server Performance Issue"


def test_application_terminated_unexpectedly() -> None:
    result = classify_incident("CRITICAL: Application terminated unexpectedly with exit code 139")
    assert result["category"] == "Application Crash"


def test_network_connection_failure() -> None:
    result = classify_incident("ERROR: Network connection failure - ECONNREFUSED to upstream host")
    assert result["category"] == "Network Failure"


def test_authentication_failure() -> None:
    result = classify_incident("ERROR: Authentication failure (HTTP 401 Unauthorized - invalid token)")
    assert result["category"] == "Authentication Failure"


def test_storage_failure() -> None:
    result = classify_incident("CRITICAL: Disk full - No space left on device /var/log")
    assert result["category"] == "Storage Failure"


def test_unknown_incident() -> None:
    result = classify_incident("Notice: Unexpected flux state reported in subsystem zephyr-7")
    assert result["category"] == "Unknown Incident"
    assert result["confidence"] == "LOW"


def test_empty_logs_classified_as_unknown() -> None:
    result = classify_incident("   ")
    assert result["category"] == "Unknown Incident"
    assert result["confidence"] == "LOW"


def test_multiline_database_log() -> None:
    logs = """
    2026-12-18T10:00:00Z ERROR [order-service] Query failed
    psycopg2.OperationalError: connection pool exhausted
    """
    result = classify_incident(logs)
    assert result["category"] == "Database Failure"
    assert result["confidence"] in {"MEDIUM", "HIGH"}


def test_optional_ai_classification_with_mock_client() -> None:
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content=json.dumps(
                        {
                            "category": "Storage Failure",
                            "explanation": "Semantic match indicates volume exhaustion.",
                            "confidence": "HIGH",
                        }
                    )
                )
            )
        ]
    )

    result = classify_incident(
        logs="Cannot persist user upload bundle because target mount rejected new blocks",
        use_ai=True,
        llm_client=mock_client,
        model="mock-llama-model",
    )
    assert result["category"] == "Storage Failure"
    assert result["method"] == "ai"
    assert result["confidence"] == "HIGH"


def test_ai_classification_fallback_on_invalid_category() -> None:
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content=json.dumps({"category": "Made Up Category", "explanation": "invalid"})
                )
            )
        ]
    )

    result = classify_incident(
        logs="HTTP 500 API failure on /checkout",
        use_ai=True,
        llm_client=mock_client,
        model="mock-llama-model",
    )
    assert result["category"] == "API Failure"
    assert result["method"] == "keyword_fallback"
