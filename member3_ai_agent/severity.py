"""Incident severity assessment system."""

from __future__ import annotations

import re
from typing import Any

from member3_ai_agent.log_parser import parse_logs

SEVERITY_LEVELS: tuple[str, ...] = ("LOW", "MEDIUM", "HIGH", "CRITICAL")

COMPLETE_OUTAGE_PATTERN = re.compile(
    r"\b(?:complete(?:ly)?\s+(?:down|unavailable|outage)|total\s+outage|all\s+requests?\s+fail(?:ing|ed)|service\s+(?:is\s+)?down|503\s+service\s+unavailable|site\s+unreachable)\b",
    re.IGNORECASE,
)
HIGH_IMPACT_LOG_PATTERN = re.compile(
    r"\b(?:500\s+internal\s+server\s+error|502\s+bad\s+gateway|504\s+gateway\s+timeout|database\s+connection\s+(?:timeout|failed|refused|unavailable)|disk\s+full|no\s+space\s+left|pool\s+exhaust(?:ed|ion)|authentication\s+failure|cpu.*9[5-9]%|cpu.*100%)\b",
    re.IGNORECASE,
)
LOW_IMPACT_LOG_PATTERN = re.compile(
    r"\b(?:deprecated|deprecation|minor|debug|info|notice|warning|warn|transient|retrying)\b",
    re.IGNORECASE,
)
CRITICAL_SERVICE_PATTERN = re.compile(
    r"\b(?:payment|checkout|billing|auth(?:entication)?|login|identity|core|gateway|orders?|database|db)\b",
    re.IGNORECASE,
)

CATEGORY_BASE_SCORES: dict[str, int] = {
    "Database Failure": 3,
    "Authentication Failure": 3,
    "Storage Failure": 3,
    "API Failure": 2,
    "Network Failure": 2,
    "Server Performance Issue": 2,
    "Application Crash": 2,  # Intentionally NOT automatic CRITICAL.
    "Unknown Incident": 1,
}


def _normalize_environment(raw_env: Any) -> str | None:
    """Normalize environment labels to prod/staging/dev or None if missing."""
    if not raw_env:
        return None
    env = str(raw_env).strip().lower()
    if env in {"prod", "production", "live"}:
        return "production"
    if env in {"stage", "staging", "preprod", "pre-prod", "uat"}:
        return "staging"
    if env in {"dev", "development", "local", "test", "testing", "sandbox", "qa"}:
        return "development"
    return env


def _parse_affected_users(context: dict[str, Any]) -> int | None:
    """Safely extract affected user count from context."""
    raw = context.get("affected_users")
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return max(0, int(raw))
    if isinstance(raw, str):
        digits = re.sub(r"[^\d]", "", raw)
        if digits:
            return int(digits)
    return None


def _parse_bool_flag(value: Any) -> bool | None:
    """Convert common truthy/falsy representations into a bool or None."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"true", "yes", "1", "down", "unavailable"}:
            return True
        if lowered in {"false", "no", "0", "up", "available"}:
            return False
    return None


def _score_to_severity(score: int) -> str:
    """Map numeric risk score to a severity tier."""
    if score >= 8:
        return "CRITICAL"
    if score >= 5:
        return "HIGH"
    if score >= 3:
        return "MEDIUM"
    return "LOW"


def detect_severity(
    logs: str,
    category: str,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Assess incident severity using log signals, category, and runtime context.

    Does not assign ``CRITICAL`` solely because an application crashed. When key
    operational context (environment, service availability, affected users) is
    missing, the returned assessment is explicitly flagged as provisional.

    Args:
        logs: Raw application error logs.
        category: Incident category string (from ``classifier.classify_incident``).
        context: Optional metadata dict such as ``environment``, ``service``,
            ``affected_users``, ``service_unavailable``, ``service_available``,
            or ``business_impact``.

    Returns:
        Dictionary with ``severity``, ``reason``, ``is_provisional``, ``score``,
        ``factors``, and ``missing_factors``.
    """
    parsed = parse_logs(logs)
    cleaned_logs = parsed["cleaned_logs"]
    safe_context = context if isinstance(context, dict) else {}

    if parsed["is_empty"] or not parsed["input_valid"]:
        return {
            "severity": "LOW",
            "reason": (
                "Severity is provisional (LOW): insufficient or empty log input "
                "was provided to determine operational impact."
            ),
            "is_provisional": True,
            "score": 0,
            "factors": {
                "category": category or "Unknown Incident",
                "environment": _normalize_environment(safe_context.get("environment")),
                "affected_users": _parse_affected_users(safe_context),
                "service_unavailable": None,
                "business_impact": safe_context.get("business_impact"),
            },
            "missing_factors": [
                "error_logs",
                "environment",
                "service_availability",
                "affected_users",
            ],
        }

    normalized_category = category if category in CATEGORY_BASE_SCORES else "Unknown Incident"
    score = CATEGORY_BASE_SCORES[normalized_category]
    reasons: list[str] = [f"Category '{normalized_category}' baseline risk"]

    # Inspect explicit context signals.
    environment = _normalize_environment(safe_context.get("environment"))
    affected_users = _parse_affected_users(safe_context)
    service_name = str(safe_context.get("service", "")).strip()
    business_impact = str(safe_context.get("business_impact", "")).strip().lower()

    unavailable_flag = _parse_bool_flag(safe_context.get("service_unavailable"))
    available_flag = _parse_bool_flag(safe_context.get("service_available"))
    completely_down_flag = _parse_bool_flag(safe_context.get("completely_unavailable"))
    if unavailable_flag is None and completely_down_flag is not None:
        unavailable_flag = completely_down_flag
    if unavailable_flag is None and available_flag is not None:
        unavailable_flag = not available_flag

    log_indicates_outage = bool(COMPLETE_OUTAGE_PATTERN.search(cleaned_logs))
    service_unavailable: bool | None = unavailable_flag
    if service_unavailable is None and log_indicates_outage:
        service_unavailable = True

    # Log-level severity signals.
    keywords = set(parsed["keywords"])
    if "CRITICAL" in keywords or "FATAL" in keywords:
        score += 2
        reasons.append("critical/fatal log keywords detected")
    elif "ERROR" in keywords or "TIMEOUT" in keywords or "FAILED" in keywords or "EXCEPTION" in keywords:
        score += 1
        reasons.append("error/failure keywords detected")
    elif "WARNING" in keywords and not HIGH_IMPACT_LOG_PATTERN.search(cleaned_logs):
        score = max(1, score - 1)
        reasons.append("warning-only log level reduces severity")

    if HIGH_IMPACT_LOG_PATTERN.search(cleaned_logs):
        score += 1
        reasons.append("high-impact failure pattern detected in logs")
    elif LOW_IMPACT_LOG_PATTERN.search(cleaned_logs) and not (
        {"CRITICAL", "FATAL", "ERROR"} & keywords
    ):
        score = max(1, score - 1)
        reasons.append("low-impact/transient indicator detected")

    # Service availability impact.
    if service_unavailable is True:
        score += 3
        reasons.append("service appears completely unavailable")
    elif service_unavailable is False:
        score = max(1, score - 1)
        reasons.append("service remains available")

    # Environment factor.
    if environment == "production":
        score += 2
        reasons.append("occurs in production environment")
    elif environment == "staging":
        score += 0
        reasons.append("occurs in staging environment")
    elif environment == "development":
        score = max(1, score - 2)
        reasons.append("occurs in non-production/development environment")

    # Affected users factor.
    if affected_users is not None:
        if affected_users >= 1000:
            score += 3
            reasons.append(f"large user impact ({affected_users} affected users)")
        elif affected_users >= 100:
            score += 2
            reasons.append(f"significant user impact ({affected_users} affected users)")
        elif affected_users >= 10:
            score += 1
            reasons.append(f"moderate user impact ({affected_users} affected users)")
        else:
            reasons.append(f"limited user impact ({affected_users} affected users)")

    # Business impact / critical service name.
    if business_impact in {"critical", "severe", "revenue-stopping"}:
        score += 2
        reasons.append(f"reported business impact is '{business_impact}'")
    elif business_impact == "high":
        score += 1
        reasons.append("reported business impact is 'high'")
    elif business_impact in {"low", "minimal", "none"}:
        score = max(1, score - 1)
        reasons.append(f"reported business impact is '{business_impact}'")

    if service_name and CRITICAL_SERVICE_PATTERN.search(service_name) and environment == "production":
        score += 1
        reasons.append(f"affects business-critical production service '{service_name}'")

    severity = _score_to_severity(score)

    # Guardrail: Never assign CRITICAL to an application crash (or other failure)
    # without clear severe production impact evidence.
    if environment == "development" and severity in {"CRITICAL", "HIGH"}:
        severity = "MEDIUM"
        reasons.append("capped at MEDIUM because environment is development")
    elif severity == "CRITICAL" and (
        environment != "production"
        and service_unavailable is not True
        and not (affected_users is not None and affected_users >= 1000)
    ):
        severity = "HIGH"
        reasons.append(
            "capped at HIGH because severe production outage or mass user impact is not confirmed"
        )
    elif normalized_category == "Application Crash" and severity == "CRITICAL" and (
        service_unavailable is not True
        and not (affected_users is not None and affected_users >= 100)
        and business_impact not in {"critical", "severe"}
    ):
        severity = "HIGH"
        reasons.append(
            "application crash not escalated to CRITICAL without confirmed outage or broad user impact"
        )

    # Identify missing information so callers know whether severity is provisional.
    missing_factors: list[str] = []
    if environment is None:
        missing_factors.append("environment")
    if service_unavailable is None:
        missing_factors.append("service_availability")
    if affected_users is None:
        missing_factors.append("affected_users")

    is_provisional = len(missing_factors) >= 2
    reason_text = "; ".join(reasons).capitalize() + "."
    if is_provisional:
        missing_label = ", ".join(missing_factors)
        reason_text = (
            f"Provisional assessment ({severity}) due to missing context "
            f"({missing_label}). {reason_text}"
        )

    return {
        "severity": severity,
        "reason": reason_text,
        "is_provisional": is_provisional,
        "score": score,
        "factors": {
            "category": normalized_category,
            "environment": environment,
            "service": service_name or None,
            "affected_users": affected_users,
            "service_unavailable": service_unavailable,
            "business_impact": business_impact or None,
        },
        "missing_factors": missing_factors,
    }
