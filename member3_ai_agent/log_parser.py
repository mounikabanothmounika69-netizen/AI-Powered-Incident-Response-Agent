"""Log parsing and preprocessing utilities for the incident response agent."""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

# Common timestamp formats found in application, server, and container logs.
TIMESTAMP_PATTERNS: tuple[re.Pattern[str], ...] = (
    # ISO 8601 / RFC 3339: 2026-12-18T22:07:16Z or 2026-12-18 22:07:16.123+05:30
    re.compile(
        r"\b\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2}(?:[.,]\d{1,6})?(?:Z|[+-]\d{2}:?\d{2})?\b"
    ),
    # Slash-separated dates: 2026/12/18 22:07:16
    re.compile(r"\b\d{4}/\d{2}/\d{2}\s+\d{2}:\d{2}:\d{2}(?:[.,]\d{1,6})?\b"),
    # Syslog format: Dec 18 22:07:16
    re.compile(
        r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}\b"
    ),
    # Common Apache/Nginx bracketed format: 18/Dec/2026:22:07:16 +0000
    re.compile(
        r"\b\d{2}/(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)/\d{4}:\d{2}:\d{2}:\d{2}(?:\s+[+-]\d{4})?\b"
    ),
)

# Error keywords tracked for downstream classification and severity assessment.
ERROR_KEYWORDS: tuple[str, ...] = (
    "CRITICAL",
    "FATAL",
    "ERROR",
    "WARNING",
    "TIMEOUT",
    "FAILED",
    "EXCEPTION",
    "TRACEBACK",
    "UNAVAILABLE",
    "REFUSED",
    "CRASHED",
    "DENIED",
    "UNAUTHORIZED",
)

# Patterns that normalize keyword variants (e.g., "timed out" -> TIMEOUT).
KEYWORD_PATTERNS: dict[str, re.Pattern[str]] = {
    "CRITICAL": re.compile(r"\b(?:critical|crit)\b", re.IGNORECASE),
    "FATAL": re.compile(r"\bfatal\b", re.IGNORECASE),
    "ERROR": re.compile(r"\b(?:error|err)\b", re.IGNORECASE),
    "WARNING": re.compile(r"\b(?:warning|warn)\b", re.IGNORECASE),
    "TIMEOUT": re.compile(r"\b(?:timeout|timed\s+out|time[\s-]?out)\b", re.IGNORECASE),
    "FAILED": re.compile(r"\b(?:failed|failure|fail)\b", re.IGNORECASE),
    "EXCEPTION": re.compile(r"\b(?:exception|error\s+raised|unhandled)\b", re.IGNORECASE),
    "TRACEBACK": re.compile(r"\b(?:traceback|stack\s*trace)\b", re.IGNORECASE),
    "UNAVAILABLE": re.compile(r"\bunavailable\b", re.IGNORECASE),
    "REFUSED": re.compile(r"\brefused\b", re.IGNORECASE),
    "CRASHED": re.compile(r"\b(?:crashed|crash|terminated\s+unexpectedly|segfault)\b", re.IGNORECASE),
    "DENIED": re.compile(r"\bdenied\b", re.IGNORECASE),
    "UNAUTHORIZED": re.compile(r"\bunauthorized\b", re.IGNORECASE),
}

STACK_TRACE_PATTERN = re.compile(
    r"(Traceback \(most recent call last\)|^\s*File \".*\", line \d+|^\s*at\s+[\w.$<>]+\(.*:\d+\)|^\s*Caused by:)",
    re.IGNORECASE | re.MULTILINE,
)

CRITICAL_LINE_PATTERN = re.compile(
    r"\b(?:error|err|critical|crit|fatal|exception|timeout|timed\s+out|failed|failure|traceback|crash(?:ed)?|unavailable|refused|denied|unauthorized)\b",
    re.IGNORECASE,
)
WARNING_LINE_PATTERN = re.compile(r"\b(?:warning|warn|deprecated|retry(?:ing)?)\b", re.IGNORECASE)


def _empty_result(
    raw_length: int = 0,
    input_valid: bool = True,
    parse_notes: list[str] | None = None,
) -> dict[str, Any]:
    """Return a consistent structured dictionary for empty or invalid inputs."""
    return {
        "raw_length": raw_length,
        "cleaned_logs": "",
        "lines": [],
        "line_count": 0,
        "is_empty": True,
        "is_multiline": False,
        "timestamps": [],
        "keywords": [],
        "keyword_counts": {},
        "error_lines": [],
        "warning_lines": [],
        "has_stack_trace": False,
        "input_valid": input_valid,
        "parse_notes": parse_notes or [],
    }


def _clean_line(line: str) -> str:
    """Normalize internal whitespace while preserving indentation hints for traces."""
    stripped = line.rstrip()
    if not stripped:
        return ""
    leading_spaces = len(stripped) - len(stripped.lstrip(" \t"))
    prefix = "  " if leading_spaces >= 2 else ""
    content = re.sub(r"[ \t]+", " ", stripped.strip())
    return f"{prefix}{content}"


def _extract_timestamps(text: str) -> list[str]:
    """Extract unique timestamps in order of appearance."""
    seen: set[str] = set()
    timestamps: list[str] = []

    matches: list[tuple[int, str]] = []
    for pattern in TIMESTAMP_PATTERNS:
        for match in pattern.finditer(text):
            matches.append((match.start(), match.group(0).strip()))

    # Sort by position in the log so timestamps preserve chronological log order.
    for _, ts in sorted(matches, key=lambda item: item[0]):
        if ts not in seen and not any(ts in existing for existing in seen):
            seen.add(ts)
            timestamps.append(ts)

    return timestamps


def _extract_keywords(text: str) -> tuple[list[str], dict[str, int]]:
    """Identify normalized error keywords and their occurrence counts."""
    counts: Counter[str] = Counter()
    for keyword in ERROR_KEYWORDS:
        pattern = KEYWORD_PATTERNS[keyword]
        found = pattern.findall(text)
        if found:
            counts[keyword] = len(found)

    ordered_keywords = [kw for kw in ERROR_KEYWORDS if counts[kw] > 0]
    return ordered_keywords, {kw: counts[kw] for kw in ordered_keywords}


def parse_logs(logs: str) -> dict[str, Any]:
    """Parse and normalize raw application error logs into structured data.

    Args:
        logs: Raw application log string (single-line or multiline).

    Returns:
        A structured dictionary containing cleaned logs, lines, timestamps,
        matched error keywords, error/warning lines, stack-trace detection,
        and input validation metadata.
    """
    notes: list[str] = []

    if logs is None:
        return _empty_result(
            raw_length=0,
            input_valid=False,
            parse_notes=["Invalid log input: received None instead of a string."],
        )

    if not isinstance(logs, str):
        return _empty_result(
            raw_length=0,
            input_valid=False,
            parse_notes=[
                f"Invalid log input: expected str, received {type(logs).__name__}."
            ],
        )

    raw_length = len(logs)
    if not logs.strip():
        return _empty_result(
            raw_length=raw_length,
            input_valid=True,
            parse_notes=["Log input is empty or contains only whitespace."],
        )

    # Normalize line endings and collapse consecutive empty lines while preserving
    # meaningful line breaks and stack-trace indentation.
    normalized_text = logs.replace("\r\n", "\n").replace("\r", "\n")
    cleaned_lines: list[str] = []
    previous_blank = False

    for raw_line in normalized_text.split("\n"):
        cleaned = _clean_line(raw_line)
        if not cleaned:
            if cleaned_lines and not previous_blank:
                previous_blank = True
            continue
        cleaned_lines.append(cleaned)
        previous_blank = False

    cleaned_logs = "\n".join(cleaned_lines)
    if not cleaned_logs:
        return _empty_result(
            raw_length=raw_length,
            input_valid=True,
            parse_notes=["No meaningful log lines remained after cleaning."],
        )

    timestamps = _extract_timestamps(cleaned_logs)
    keywords, keyword_counts = _extract_keywords(cleaned_logs)

    error_lines: list[str] = []
    warning_lines: list[str] = []
    for line in cleaned_lines:
        stripped = line.strip()
        if CRITICAL_LINE_PATTERN.search(stripped):
            error_lines.append(stripped)
        elif WARNING_LINE_PATTERN.search(stripped):
            warning_lines.append(stripped)

    has_stack_trace = bool(STACK_TRACE_PATTERN.search(cleaned_logs))
    is_multiline = len(cleaned_lines) > 1

    if is_multiline:
        notes.append(f"Parsed {len(cleaned_lines)} non-empty log lines.")
    if has_stack_trace:
        notes.append("Stack trace detected and preserved.")
    if not timestamps:
        notes.append("No timestamps detected in log input.")
    if not keywords:
        notes.append("No standard error keywords detected in log input.")

    return {
        "raw_length": raw_length,
        "cleaned_logs": cleaned_logs,
        "lines": cleaned_lines,
        "line_count": len(cleaned_lines),
        "is_empty": False,
        "is_multiline": is_multiline,
        "timestamps": timestamps,
        "keywords": keywords,
        "keyword_counts": keyword_counts,
        "error_lines": error_lines,
        "warning_lines": warning_lines,
        "has_stack_trace": has_stack_trace,
        "input_valid": True,
        "parse_notes": notes,
    }
