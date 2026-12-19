"""Incident classification module combining weighted heuristics and optional AI."""

from __future__ import annotations

import json
import os
import re
from typing import Any

from member3_ai_agent.log_parser import parse_logs
from member3_ai_agent.prompts import (
    ALLOWED_CATEGORIES,
    CLASSIFICATION_SYSTEM_PROMPT,
    build_classification_user_prompt,
)

# Each category maps to a list of (regex_pattern, weight, human_label).
# Weights favor specific subsystem evidence (e.g., database/auth) over generic words
# such as "connection" or "timeout" so compound errors classify accurately.
CLASSIFICATION_RULES: dict[str, list[tuple[re.Pattern[str], int, str]]] = {
    "Database Failure": [
        (re.compile(r"\b(?:database|db)\b", re.IGNORECASE), 4, "database"),
        (
            re.compile(
                r"\b(?:postgres(?:ql)?|mysql|mariadb|mongodb|mongo|sqlite|oracle|mssql|redis|dynamodb|cassandra)\b",
                re.IGNORECASE,
            ),
            4,
            "database engine",
        ),
        (re.compile(r"\b(?:sqlstate|deadlock|query\s+failed|syntax\s+error.*sql|sql\s+error)\b", re.IGNORECASE), 5, "SQL/query failure"),
        (re.compile(r"\b(?:connection\s+pool|pool\s+exhaust(?:ed|ion)|too\s+many\s+connections)\b", re.IGNORECASE), 5, "connection pool issue"),
        (re.compile(r"\b(?:database|db)\s+(?:connection|timeout|unavailable|error|failure)\b", re.IGNORECASE), 6, "database failure phrase"),
        (re.compile(r"\b(?:ora-\d{4,5}|psycopg2?|sqlalchemy|jdbc|prisma|sequelize)\b", re.IGNORECASE), 4, "database driver/ORM"),
        (re.compile(r"\b(?:replication\s+lag|transaction\s+rolled\s+back|lock\s+wait\s+timeout)\b", re.IGNORECASE), 4, "database transaction/replication issue"),
    ],
    "API Failure": [
        (re.compile(r"\b(?:http\s*5\d{2}|status(?:\s+code)?\s*[:=]?\s*5\d{2}|500\s+internal\s+server\s+error|502\s+bad\s+gateway|503\s+service\s+unavailable|504\s+gateway\s+timeout)\b", re.IGNORECASE), 6, "HTTP 5xx error"),
        (re.compile(r"\b(?:http\s*4(?:00|04|05|09|22|29)|rate\s+limit(?:ed)?|too\s+many\s+requests)\b", re.IGNORECASE), 4, "HTTP 4xx/rate-limit error"),
        (re.compile(r"\b(?:api\s+(?:failure|error|timeout|unavailable)|rest\s+api|graphql|webhook)\b", re.IGNORECASE), 5, "API error phrase"),
        (re.compile(r"\b(?:endpoint|upstream\s+service|downstream\s+service|bad\s+gateway|invalid\s+json\s+response|malformed\s+response)\b", re.IGNORECASE), 4, "endpoint/upstream response issue"),
        (re.compile(r"\b(?:get|post|put|patch|delete)\s+/\S+", re.IGNORECASE), 3, "HTTP endpoint request"),
        (re.compile(r"\b(?:grpc|soap|fastapi|flask|express)\b.*\b(?:error|fail(?:ed)?|timeout)\b", re.IGNORECASE), 3, "API framework failure"),
    ],
    "Server Performance Issue": [
        (re.compile(r"\bcpu(?:\s+(?:utilization|usage|load))?\s*(?:at|is|reached|:|=)?\s*(?:8[5-9]|9\d|100)\s*%", re.IGNORECASE), 6, "high CPU utilization"),
        (re.compile(r"\b(?:memory|ram|heap)(?:\s+(?:utilization|usage))?\s*(?:at|is|reached|:|=)?\s*(?:8[5-9]|9\d|100)\s*%", re.IGNORECASE), 6, "high memory utilization"),
        (re.compile(r"\b(?:high\s+(?:cpu|memory|latency|load)|memory\s+leak|gc\s+pause|garbage\s+collection\s+overhead|cpu\s+throttl(?:ing|ed))\b", re.IGNORECASE), 5, "resource saturation"),
        (re.compile(r"\b(?:load\s+average|slow\s+response|latency\s+spike|degraded\s+performance|response\s+time\s+exceeded|queue\s+backlog)\b", re.IGNORECASE), 4, "performance degradation"),
        (re.compile(r"\b(?:worker\s+pool\s+saturated|thread\s+pool\s+exhaust(?:ed|ion)|event\s+loop\s+lag)\b", re.IGNORECASE), 4, "concurrency saturation"),
    ],
    "Application Crash": [
        (re.compile(r"\b(?:terminated\s+unexpectedly|unexpected\s+termination|process\s+(?:crashed|exited|died)|application\s+crash(?:ed)?)\b", re.IGNORECASE), 6, "unexpected termination"),
        (re.compile(r"\b(?:segfault|segmentation\s+fault|core\s+dump(?:ed)?|sigkill|sigsegv|sigabrt|exit\s+code\s+(?:137|139|134|1))\b", re.IGNORECASE), 6, "fatal signal/exit code"),
        (re.compile(r"\b(?:oom[\s-]?kill(?:ed)?|outofmemoryerror|out\s+of\s+memory|fatal\s+error|kernel\s+panic|panic:)\b", re.IGNORECASE), 5, "fatal crash/OOM"),
        (re.compile(r"\b(?:unhandled\s+exception|uncaught\s+(?:exception|typeerror|referenceerror)|nullpointerexception|keyerror|attributeerror|zero\s*division\s*error|stack\s*overflow)\b", re.IGNORECASE), 5, "unhandled runtime exception"),
        (re.compile(r"traceback\s+\(most\s+recent\s+call\s+last\)", re.IGNORECASE), 3, "Python traceback"),
    ],
    "Network Failure": [
        (re.compile(r"\b(?:network\s+(?:connection|error|failure|timeout|unreachable)|no\s+route\s+to\s+host|host\s+unreachable)\b", re.IGNORECASE), 6, "network failure phrase"),
        (re.compile(r"\b(?:dns\s+(?:resolution|lookup|timeout|fail(?:ed)?)|nxdomain|eai_again|name\s+or\s+service\s+not\s+known)\b", re.IGNORECASE), 5, "DNS failure"),
        (re.compile(r"\b(?:connection\s+refused|econnrefused|econnreset|connection\s+reset\s+by\s+peer|ehostunreach|enetunreach|broken\s+pipe)\b", re.IGNORECASE), 5, "socket connection error"),
        (re.compile(r"\b(?:packet\s+loss|tls\s+handshake|ssl\s+handshake|socket\s+timeout|firewall\s+blocked|vpn\s+disconnected|mtu\s+mismatch)\b", re.IGNORECASE), 4, "transport/TLS issue"),
        (re.compile(r"\b(?:network|socket|tcp|udp)\b", re.IGNORECASE), 2, "network term"),
    ],
    "Authentication Failure": [
        (re.compile(r"\b(?:authentication\s+(?:failed|failure|error)|auth\s+(?:failed|failure|error)|login\s+failed|invalid\s+credentials)\b", re.IGNORECASE), 6, "authentication failure phrase"),
        (re.compile(r"\b(?:unauthorized|http\s*401|status(?:\s+code)?\s*[:=]?\s*401|forbidden|http\s*403|status(?:\s+code)?\s*[:=]?\s*403)\b", re.IGNORECASE), 5, "HTTP 401/403 authorization error"),
        (re.compile(r"\b(?:invalid\s+token|expired\s+token|token\s+(?:expired|invalid|revoked)|jwt\s+(?:error|expired|invalid)|oauth|saml|sso|mfa)\b", re.IGNORECASE), 5, "token/SSO failure"),
        (re.compile(r"\b(?:access\s+denied|permission\s+denied|signature\s+verification\s+failed|invalid\s+api\s+key|missing\s+credentials)\b", re.IGNORECASE), 4, "access/credential denial"),
    ],
    "Storage Failure": [
        (re.compile(r"\b(?:disk\s+full|no\s+space\s+left(?:\s+on\s+device)?|enospc|out\s+of\s+disk\s+space|quota\s+exceeded)\b", re.IGNORECASE), 6, "disk space exhaustion"),
        (re.compile(r"\b(?:storage\s+(?:failure|error|full|unavailable)|volume\s+(?:full|mount\s+failed|unavailable)|i/o\s+error|read-only\s+file\s+system)\b", re.IGNORECASE), 5, "storage/filesystem failure"),
        (re.compile(r"\b(?:s3\s+(?:error|bucket|access|upload\s+failed)|blob\s+storage|efs|ebs|nfs|inode\s+exhaust(?:ed|ion)|corrupted\s+file)\b", re.IGNORECASE), 4, "object/block storage issue"),
        (re.compile(r"\b(?:disk|filesystem|file\s+system|write\s+failed|failed\s+to\s+write\s+file)\b", re.IGNORECASE), 3, "disk/write term"),
    ],
}

UNKNOWN_CATEGORY = "Unknown Incident"
MIN_CONFIDENCE_SCORE = 3


def _strip_code_fences(text: str) -> str:
    """Remove surrounding markdown code fences if a model accidentally adds them."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _keyword_classify(cleaned_logs: str) -> dict[str, Any]:
    """Perform weighted heuristic classification against parsed log text."""
    scores: list[dict[str, Any]] = []

    for category, rules in CLASSIFICATION_RULES.items():
        total_score = 0
        matched_signals: list[str] = []
        for pattern, weight, label in rules:
            if pattern.search(cleaned_logs):
                total_score += weight
                matched_signals.append(label)

        if total_score > 0:
            scores.append(
                {
                    "category": category,
                    "score": total_score,
                    "matched_signals": matched_signals,
                }
            )

    scores.sort(key=lambda item: item["score"], reverse=True)

    if not scores or scores[0]["score"] < MIN_CONFIDENCE_SCORE:
        return {
            "category": UNKNOWN_CATEGORY,
            "explanation": (
                "Insufficient recognizable failure signals to assign a specific "
                "incident category reliably."
            ),
            "confidence": "LOW",
            "method": "keyword",
            "matched_signals": [],
            "candidate_categories": scores[:3],
        }

    top = scores[0]
    runner_up_score = scores[1]["score"] if len(scores) > 1 else 0
    margin = top["score"] - runner_up_score

    if top["score"] >= 8 and margin >= 3:
        confidence = "HIGH"
    elif top["score"] >= 5 and margin >= 2:
        confidence = "MEDIUM"
    else:
        confidence = "LOW"

    signals_text = ", ".join(top["matched_signals"])
    explanation = (
        f"Classified as '{top['category']}' based on detected signals: {signals_text}."
    )
    if runner_up_score > 0 and margin <= 2:
        explanation += (
            f" Secondary signals also resemble '{scores[1]['category']}' "
            f"(review full context to confirm)."
        )

    return {
        "category": top["category"],
        "explanation": explanation,
        "confidence": confidence,
        "method": "keyword",
        "matched_signals": top["matched_signals"],
        "candidate_categories": scores[:3],
    }


def _ai_classify(
    cleaned_logs: str,
    heuristic_result: dict[str, Any],
    llm_client: Any | None = None,
    model: str | None = None,
) -> dict[str, Any] | None:
    """Optionally refine classification via Groq LLM, returning None on failure."""
    active_model = (model or os.getenv("GROQ_MODEL", "")).strip()
    api_key = os.getenv("GROQ_API_KEY", "").strip()

    if llm_client is None:
        if not api_key or not active_model:
            return None
        try:
            from groq import Groq

            llm_client = Groq(api_key=api_key)
        except Exception:
            return None
    elif not active_model:
        return None

    try:
        user_prompt = build_classification_user_prompt(cleaned_logs, heuristic_result)
        response = llm_client.chat.completions.create(
            model=active_model,
            messages=[
                {"role": "system", "content": CLASSIFICATION_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.0,
            response_format={"type": "json_object"},
        )
        raw_content = response.choices[0].message.content
        if not raw_content:
            return None

        parsed = json.loads(_strip_code_fences(raw_content))
        category = parsed.get("category")
        if category not in ALLOWED_CATEGORIES:
            return None

        confidence = str(parsed.get("confidence", "MEDIUM")).upper()
        if confidence not in {"LOW", "MEDIUM", "HIGH"}:
            confidence = "MEDIUM"

        explanation = str(
            parsed.get("explanation")
            or f"AI classified the incident as '{category}'."
        ).strip()

        return {
            "category": category,
            "explanation": explanation,
            "confidence": confidence,
            "method": "ai",
            "matched_signals": heuristic_result.get("matched_signals", []),
            "candidate_categories": heuristic_result.get("candidate_categories", []),
        }
    except Exception:
        return None


def classify_incident(
    logs: str,
    use_ai: bool = False,
    llm_client: Any | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    """Classify an incident into one of the eight standard incident categories.

    Starts with weighted pattern/keyword classification so the module works offline
    and without an API key. When ``use_ai=True`` (and a Groq client/key + model are
    available), it invokes AI-based classification and falls back safely to the
    heuristic result on any failure.

    Args:
        logs: Raw application error logs.
        use_ai: Whether to use AI classification to refine or resolve ambiguous logs.
        llm_client: Optional pre-initialized Groq-compatible client (useful for tests).
        model: Optional Groq model name (defaults to ``GROQ_MODEL`` env var).

    Returns:
        Dictionary with ``category``, ``explanation``, ``confidence``, ``method``,
        ``matched_signals``, and ``candidate_categories``.
    """
    parsed = parse_logs(logs)
    if parsed["is_empty"] or not parsed["input_valid"]:
        reason = (
            parsed["parse_notes"][0]
            if parsed["parse_notes"]
            else "No valid log content provided."
        )
        return {
            "category": UNKNOWN_CATEGORY,
            "explanation": f"Cannot classify incident: {reason}",
            "confidence": "LOW",
            "method": "keyword",
            "matched_signals": [],
            "candidate_categories": [],
        }

    heuristic_result = _keyword_classify(parsed["cleaned_logs"])

    # Use AI classification when explicitly requested and either a client is supplied
    # or the heuristic result is low confidence / unknown.
    should_call_ai = use_ai and (
        llm_client is not None
        or heuristic_result["category"] == UNKNOWN_CATEGORY
        or heuristic_result["confidence"] == "LOW"
    )
    if should_call_ai:
        ai_result = _ai_classify(
            cleaned_logs=parsed["cleaned_logs"],
            heuristic_result=heuristic_result,
            llm_client=llm_client,
            model=model,
        )
        if ai_result is not None:
            return ai_result
        fallback = dict(heuristic_result)
        fallback["method"] = "keyword_fallback"
        return fallback

    return heuristic_result
