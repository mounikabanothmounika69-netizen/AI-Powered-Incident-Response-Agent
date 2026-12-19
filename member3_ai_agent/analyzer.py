"""Main Groq-powered incident analysis engine for Member 3."""

from __future__ import annotations

import json
import os
import re
from typing import Any, Literal

from dotenv import load_dotenv
from groq import Groq
from pydantic import BaseModel, Field, ValidationError, field_validator

from member3_ai_agent.classifier import classify_incident
from member3_ai_agent.log_parser import parse_logs
from member3_ai_agent.prompts import (
    ALLOWED_CATEGORIES,
    INCIDENT_ANALYSIS_SYSTEM_PROMPT,
    build_analysis_user_prompt,
)
from member3_ai_agent.recommender import normalize_memories, recommend_solution
from member3_ai_agent.severity import detect_severity

load_dotenv()

SeverityLevel = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
ConfidenceLevel = Literal["LOW", "MEDIUM", "HIGH"]
StepType = Literal["diagnostic", "corrective"]


class IncidentAnalysisError(Exception):
    """Base error raised internally by the incident analyzer."""


class MissingAPIKeyError(IncidentAnalysisError):
    """Raised when GROQ_API_KEY is missing or empty."""


class MissingModelConfigError(IncidentAnalysisError):
    """Raised when GROQ_MODEL is missing or empty."""


class InvalidLLMResponseError(IncidentAnalysisError):
    """Raised when the LLM returns malformed JSON or schema-invalid data."""


class RecommendedAction(BaseModel):
    """Validated structure for a single recommended troubleshooting/remediation step."""

    action: str = Field(..., min_length=1)
    reason: str = Field(..., min_length=1)
    priority: SeverityLevel = "MEDIUM"
    step_type: StepType = "diagnostic"
    human_approval_required: bool = True
    memory_influenced: bool = False
    memory_outcome: str | None = None

    @field_validator("priority", mode="before")
    @classmethod
    def normalize_priority(cls, value: Any) -> str:
        text = str(value or "MEDIUM").strip().upper()
        if text not in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}:
            return "MEDIUM"
        return text

    @field_validator("step_type", mode="before")
    @classmethod
    def normalize_step_type(cls, value: Any) -> str:
        text = str(value or "diagnostic").strip().lower()
        return text if text in {"diagnostic", "corrective"} else "diagnostic"


class HistoricalContext(BaseModel):
    """Validated structure capturing whether Hindsight memories were used."""

    memory_used: bool = False
    relevant_memories: list[dict[str, Any]] = Field(default_factory=list)


class IncidentAnalysisResult(BaseModel):
    """Validated structured incident analysis output."""

    category: str
    severity: SeverityLevel
    severity_reason: str = Field(..., min_length=1)
    summary: str = Field(..., min_length=1)
    possible_root_causes: list[str] = Field(default_factory=list)
    confirmed_root_causes: list[str] = Field(default_factory=list)
    historical_context: HistoricalContext = Field(default_factory=HistoricalContext)
    recommended_actions: list[RecommendedAction] = Field(default_factory=list)
    confidence: ConfidenceLevel = "MEDIUM"
    additional_information_needed: list[str] = Field(default_factory=list)
    human_approval_required: bool = True
    error: str | None = None

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str) -> str:
        cleaned = str(value or "").strip()
        if cleaned not in ALLOWED_CATEGORIES:
            raise ValueError(
                f"Invalid category '{cleaned}'. Must be one of {list(ALLOWED_CATEGORIES)}."
            )
        return cleaned

    @field_validator("severity", mode="before")
    @classmethod
    def normalize_severity(cls, value: Any) -> str:
        return str(value or "").strip().upper()

    @field_validator("confidence", mode="before")
    @classmethod
    def normalize_confidence(cls, value: Any) -> str:
        text = str(value or "MEDIUM").strip().upper()
        if text not in {"LOW", "MEDIUM", "HIGH"}:
            raise ValueError(
                f"Invalid confidence '{text}'. Must be LOW, MEDIUM, or HIGH."
            )
        return text


def _sanitize_error_message(message: str, api_key: str | None = None) -> str:
    """Redact API keys or token-like strings from error messages."""
    sanitized = str(message)
    if api_key and api_key.strip():
        sanitized = sanitized.replace(api_key.strip(), "[REDACTED]")
    sanitized = re.sub(r"\bgsk_[A-Za-z0-9_-]{8,}\b", "[REDACTED]", sanitized)
    return sanitized


def _strip_code_fences(text: str) -> str:
    """Strip optional markdown code fences around JSON output."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _parse_llm_json(raw_content: Any) -> dict[str, Any]:
    """Parse raw LLM content as a JSON object or raise InvalidLLMResponseError."""
    if not isinstance(raw_content, str) or not raw_content.strip():
        raise InvalidLLMResponseError("LLM returned an empty or non-text response.")

    cleaned = _strip_code_fences(raw_content)
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise InvalidLLMResponseError(
            f"LLM response was not valid JSON: {exc.msg}."
        ) from exc

    if not isinstance(parsed, dict):
        raise InvalidLLMResponseError(
            f"LLM response must be a JSON object, got {type(parsed).__name__}."
        )
    return parsed


def _build_default_additional_info(
    severity_result: dict[str, Any],
    parsed_logs: dict[str, Any],
) -> list[str]:
    """Generate helpful follow-up questions when logs or context are incomplete."""
    needed: list[str] = []
    missing = severity_result.get("missing_factors", [])
    if "environment" in missing:
        needed.append("Specify the environment (production, staging, or development).")
    if "service_availability" in missing:
        needed.append("Confirm whether the service is completely unavailable or degraded.")
    if "affected_users" in missing:
        needed.append("Provide an estimate of the number of affected users.")
    if not parsed_logs.get("timestamps"):
        needed.append("Provide incident timestamps to correlate with metrics and deployments.")
    return needed


def _build_fallback_result(
    classification: dict[str, Any],
    severity_result: dict[str, Any],
    parsed_logs: dict[str, Any],
    normalized_memories: list[dict[str, Any]],
    error_message: str,
    summary_override: str | None = None,
) -> dict[str, Any]:
    """Build a validated structured result when the LLM cannot be used."""
    category = classification.get("category", "Unknown Incident")
    severity = severity_result.get("severity", "LOW")
    memory_used = bool(normalized_memories)

    summary = summary_override or (
        f"{category} detected from log analysis (automated fallback; AI analysis unavailable)."
    )
    if parsed_logs.get("is_empty"):
        summary = "No incident logs were provided for analysis."

    base_analysis: dict[str, Any] = {
        "category": category,
        "severity": severity,
        "historical_context": {
            "memory_used": memory_used,
            "relevant_memories": normalized_memories,
        },
    }
    recommended_actions = recommend_solution(base_analysis, memories=normalized_memories)

    additional_info = _build_default_additional_info(severity_result, parsed_logs)
    additional_info.append(
        "Resolve the AI analyzer error and re-run for deeper LLM-assisted root-cause analysis."
    )

    possible_causes = (
        [classification.get("explanation", "")]
        if classification.get("explanation") and not parsed_logs.get("is_empty")
        else []
    )

    result = IncidentAnalysisResult(
        category=category,
        severity=severity,
        severity_reason=severity_result.get(
            "reason", "Provisional severity based on available information."
        ),
        summary=summary,
        possible_root_causes=possible_causes,
        confirmed_root_causes=[],
        historical_context=HistoricalContext(
            memory_used=memory_used,
            relevant_memories=normalized_memories,
        ),
        recommended_actions=[
            RecommendedAction.model_validate(item) for item in recommended_actions
        ],
        confidence="LOW",
        additional_information_needed=additional_info,
        human_approval_required=True,
        error=error_message,
    )
    return result.model_dump(exclude_none=True)


def _normalize_relevant_memories(
    llm_memories: Any,
    supplied_memories: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Prevent fabricated memories when no historical memories were supplied."""
    if not supplied_memories:
        return []
    if isinstance(llm_memories, list) and llm_memories:
        normalized: list[dict[str, Any]] = []
        for item in llm_memories:
            if isinstance(item, dict):
                normalized.append(item)
            elif isinstance(item, str) and item.strip():
                normalized.append({"incident": item.strip()})
        if normalized:
            return normalized
    return supplied_memories


def _validate_and_merge_result(
    llm_payload: dict[str, Any],
    classification: dict[str, Any],
    severity_result: dict[str, Any],
    parsed_logs: dict[str, Any],
    supplied_memories: list[dict[str, Any]],
) -> dict[str, Any]:
    """Validate LLM JSON payload with Pydantic and enforce safety invariants."""
    payload = dict(llm_payload)

    # Ensure historical context never fabricates memories when none were passed in.
    raw_hist = payload.get("historical_context")
    raw_relevant = raw_hist.get("relevant_memories") if isinstance(raw_hist, dict) else None
    if not supplied_memories:
        payload["historical_context"] = {
            "memory_used": False,
            "relevant_memories": [],
        }
    else:
        relevant = _normalize_relevant_memories(raw_relevant, supplied_memories)
        llm_memory_used = (
            bool(raw_hist.get("memory_used")) if isinstance(raw_hist, dict) else True
        )
        payload["historical_context"] = {
            "memory_used": llm_memory_used or bool(relevant),
            "relevant_memories": relevant,
        }

    # Ensure recommended_actions is populated and safe.
    if not payload.get("recommended_actions"):
        fallback_actions = recommend_solution(
            {
                "category": payload.get("category") or classification["category"],
                "severity": payload.get("severity") or severity_result["severity"],
                "historical_context": payload["historical_context"],
            },
            memories=supplied_memories,
        )
        payload["recommended_actions"] = fallback_actions

    # Keep human approval required for safety on corrective actions.
    payload["human_approval_required"] = True

    # Ensure missing context details remain visible if severity is provisional.
    if severity_result.get("is_provisional") and not payload.get(
        "additional_information_needed"
    ):
        payload["additional_information_needed"] = _build_default_additional_info(
            severity_result, parsed_logs
        )

    try:
        validated = IncidentAnalysisResult.model_validate(payload)
    except ValidationError as exc:
        raise InvalidLLMResponseError(
            f"LLM response failed schema validation: {exc.errors()[0]['msg']} "
            f"(field: {'.'.join(str(p) for p in exc.errors()[0]['loc'])})."
        ) from exc

    return validated.model_dump(exclude_none=True)


def _get_groq_config() -> tuple[str, str]:
    """Load and validate GROQ_API_KEY and GROQ_MODEL from environment variables."""
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key or api_key == "your_groq_api_key":
        raise MissingAPIKeyError(
            "GROQ_API_KEY is missing or not configured. "
            "Set GROQ_API_KEY in your .env file or environment variables."
        )

    model = os.getenv("GROQ_MODEL", "").strip()
    if not model or model == "your_supported_groq_model":
        raise MissingModelConfigError(
            "GROQ_MODEL is missing or not configured. "
            "Set GROQ_MODEL in your .env file or environment variables to a "
            "Groq-supported Llama model."
        )
    return api_key, model


def analyze_incident(
    logs: str,
    memories: Any = None,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Analyze an incident using log parsing, classification, severity, Hindsight memories, and Groq LLM.

    This is the primary entry point for Member 3's AI Agent and Incident Analysis
    module. It accepts optional historical memories from Member 2's Hindsight
    module and returns a Pydantic-validated dictionary. Missing API keys,
    API errors, and invalid LLM responses are handled gracefully without leaking
    credentials.

    Args:
        logs: Raw application error log string.
        memories: Optional historical incident memories from Member 2's Hindsight
            module (list of dicts, dict, or None). Treated strictly as untrusted data.
        context: Optional operational context (e.g., ``service``, ``environment``,
            ``affected_users``, ``service_unavailable``, ``business_impact``).

    Returns:
        Validated structured incident analysis dictionary.
    """
    parsed_logs = parse_logs(logs)
    normalized_memories = normalize_memories(memories)
    classification = classify_incident(logs)
    severity_result = detect_severity(
        logs=logs,
        category=classification["category"],
        context=context,
    )

    if parsed_logs["is_empty"] or not parsed_logs["input_valid"]:
        error_note = (
            parsed_logs["parse_notes"][0]
            if parsed_logs["parse_notes"]
            else "No valid logs provided."
        )
        return _build_fallback_result(
            classification=classification,
            severity_result=severity_result,
            parsed_logs=parsed_logs,
            normalized_memories=normalized_memories,
            error_message=error_note,
            summary_override="Unable to analyze incident because no valid logs were provided.",
        )

    api_key: str | None = None
    try:
        api_key, model = _get_groq_config()
        client = Groq(api_key=api_key)

        user_prompt = build_analysis_user_prompt(
            parsed_logs=parsed_logs,
            classification=classification,
            severity=severity_result,
            memories=normalized_memories,
            context=context,
        )

        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": INCIDENT_ANALYSIS_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.1,
            response_format={"type": "json_object"},
        )

        raw_content = None
        if response and getattr(response, "choices", None):
            message = getattr(response.choices[0], "message", None)
            raw_content = getattr(message, "content", None)

        llm_payload = _parse_llm_json(raw_content)
        return _validate_and_merge_result(
            llm_payload=llm_payload,
            classification=classification,
            severity_result=severity_result,
            parsed_logs=parsed_logs,
            supplied_memories=normalized_memories,
        )

    except (MissingAPIKeyError, MissingModelConfigError, InvalidLLMResponseError) as exc:
        safe_error = _sanitize_error_message(str(exc), api_key)
        return _build_fallback_result(
            classification=classification,
            severity_result=severity_result,
            parsed_logs=parsed_logs,
            normalized_memories=normalized_memories,
            error_message=safe_error,
        )
    except Exception as exc:
        safe_error = _sanitize_error_message(
            f"Groq API request failed ({type(exc).__name__}): {exc}",
            api_key,
        )
        return _build_fallback_result(
            classification=classification,
            severity_result=severity_result,
            parsed_logs=parsed_logs,
            normalized_memories=normalized_memories,
            error_message=safe_error,
        )
