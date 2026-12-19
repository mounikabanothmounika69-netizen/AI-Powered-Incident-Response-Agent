"""Unit tests for severity.detect_severity."""

from member3_ai_agent.severity import detect_severity


def test_application_crash_not_automatically_critical() -> None:
    result = detect_severity(
        logs="ERROR: Application terminated unexpectedly",
        category="Application Crash",
        context=None,
    )
    assert result["severity"] != "CRITICAL"
    assert result["is_provisional"] is True
    assert "provisional" in result["reason"].lower()


def test_application_crash_in_development_is_not_critical() -> None:
    result = detect_severity(
        logs="CRITICAL: Application terminated unexpectedly with segfault",
        category="Application Crash",
        context={
            "environment": "development",
            "affected_users": 1,
            "service_unavailable": False,
        },
    )
    assert result["severity"] in {"LOW", "MEDIUM"}
    assert result["is_provisional"] is False


def test_production_outage_with_high_user_impact_is_critical() -> None:
    result = detect_severity(
        logs="CRITICAL: Database connection timeout - service is completely unavailable",
        category="Database Failure",
        context={
            "service": "Payment API",
            "environment": "production",
            "affected_users": 2500,
            "service_unavailable": True,
            "business_impact": "critical",
        },
    )
    assert result["severity"] == "CRITICAL"
    assert result["is_provisional"] is False


def test_http_500_api_failure_production_high() -> None:
    result = detect_severity(
        logs="ERROR: HTTP 500 API failure on /orders",
        category="API Failure",
        context={
            "service": "Orders API",
            "environment": "production",
            "affected_users": 120,
            "service_unavailable": False,
        },
    )
    assert result["severity"] in {"HIGH", "CRITICAL"}
    assert result["is_provisional"] is False


def test_empty_logs_marked_provisional_low() -> None:
    result = detect_severity(logs="", category="Unknown Incident", context={})
    assert result["severity"] == "LOW"
    assert result["is_provisional"] is True
    assert "error_logs" in result["missing_factors"]


def test_warning_only_cpu_missing_context_is_provisional() -> None:
    result = detect_severity(
        logs="WARNING: CPU utilization at 98%",
        category="Server Performance Issue",
    )
    assert result["is_provisional"] is True
    assert result["severity"] in {"LOW", "MEDIUM", "HIGH"}
    assert "environment" in result["missing_factors"]
