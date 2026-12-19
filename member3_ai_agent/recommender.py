"""Incident solution recommendation module with Hindsight memory awareness."""

from __future__ import annotations

from typing import Any

PRIORITY_RANK: dict[str, int] = {
    "CRITICAL": 4,
    "HIGH": 3,
    "MEDIUM": 2,
    "LOW": 1,
}

# Safe, human-approved baseline playbooks per incident category.
# Every action explicitly distinguishes diagnostic checks from corrective actions.
CATEGORY_PLAYBOOKS: dict[str, list[dict[str, Any]]] = {
    "Database Failure": [
        {
            "action": "Check active database connections, lock waits, and connection pool metrics",
            "reason": "Connection pool exhaustion or long-running queries commonly trigger database timeouts.",
            "priority": "HIGH",
            "step_type": "diagnostic",
            "human_approval_required": False,
        },
        {
            "action": "Verify database service health, network reachability, and recent schema/config changes",
            "reason": "Confirms whether the database host is overloaded, unreachable, or affected by a recent deployment.",
            "priority": "HIGH",
            "step_type": "diagnostic",
            "human_approval_required": False,
        },
        {
            "action": "Review and, after engineering approval, tune connection pool limits or query timeouts in a controlled rollout",
            "reason": "Addresses pool exhaustion without causing uncontrolled load spikes on the database.",
            "priority": "MEDIUM",
            "step_type": "corrective",
            "human_approval_required": True,
        },
    ],
    "API Failure": [
        {
            "action": "Inspect failing API endpoint logs, HTTP status codes, and upstream dependency health",
            "reason": "Distinguishes internal application bugs from downstream service failures causing HTTP 5xx responses.",
            "priority": "HIGH",
            "step_type": "diagnostic",
            "human_approval_required": False,
        },
        {
            "action": "Check recent API deployments, route configuration changes, and rate-limiting metrics",
            "reason": "Recent releases or misconfigured quotas frequently trigger sudden API failures.",
            "priority": "HIGH",
            "step_type": "diagnostic",
            "human_approval_required": False,
        },
        {
            "action": "Prepare a staged rollback or configuration fix for the affected endpoint and obtain approval before applying",
            "reason": "Safely restores API stability without introducing unverified production changes.",
            "priority": "MEDIUM",
            "step_type": "corrective",
            "human_approval_required": True,
        },
    ],
    "Server Performance Issue": [
        {
            "action": "Inspect CPU, memory, I/O wait, and top resource-consuming processes on affected hosts",
            "reason": "Identifies the exact bottleneck behind high utilization or latency spikes.",
            "priority": "HIGH",
            "step_type": "diagnostic",
            "human_approval_required": False,
        },
        {
            "action": "Correlate resource spikes with traffic volume, batch jobs, or recent deployments",
            "reason": "Determines whether saturation stems from load growth, runaway jobs, or a code regression.",
            "priority": "HIGH",
            "step_type": "diagnostic",
            "human_approval_required": False,
        },
        {
            "action": "Draft a capacity scaling or workload throttling change for human approval before modifying production",
            "reason": "Relieves resource pressure safely while preserving service predictability.",
            "priority": "MEDIUM",
            "step_type": "corrective",
            "human_approval_required": True,
        },
    ],
    "Application Crash": [
        {
            "action": "Collect the full stack trace, exit code, and container/host OOM events around the crash timestamp",
            "reason": "Pinpoints whether the crash was caused by an unhandled exception, fatal signal, or memory exhaustion.",
            "priority": "HIGH",
            "step_type": "diagnostic",
            "human_approval_required": False,
        },
        {
            "action": "Compare crashing version, environment variables, and recent commits against the last known healthy release",
            "reason": "Highlights regressions or misconfigurations introduced before the termination.",
            "priority": "HIGH",
            "step_type": "diagnostic",
            "human_approval_required": False,
        },
        {
            "action": "Prepare a targeted patch or controlled rollback to the last healthy build and request approval to deploy",
            "reason": "Restores application stability while avoiding blind repeated restarts that mask root causes.",
            "priority": "MEDIUM",
            "step_type": "corrective",
            "human_approval_required": True,
        },
    ],
    "Network Failure": [
        {
            "action": "Run read-only connectivity, DNS resolution, and TLS certificate checks between affected services",
            "reason": "Isolates DNS issues, routing failures, refused ports, or expired certificates.",
            "priority": "HIGH",
            "step_type": "diagnostic",
            "human_approval_required": False,
        },
        {
            "action": "Review firewall rules, load balancer health checks, and recent network policy changes",
            "reason": "Identifies blocked traffic paths or misconfigured routing updates.",
            "priority": "HIGH",
            "step_type": "diagnostic",
            "human_approval_required": False,
        },
        {
            "action": "Propose corrective routing, DNS, or firewall updates for human review and approval before applying",
            "reason": "Prevents unintended traffic disruption or security exposure during recovery.",
            "priority": "MEDIUM",
            "step_type": "corrective",
            "human_approval_required": True,
        },
    ],
    "Authentication Failure": [
        {
            "action": "Verify identity provider health, token expiration settings, and clock synchronization across servers",
            "reason": "IdP outages, rotated keys, or clock skew commonly trigger widespread 401/403 or token errors.",
            "priority": "HIGH",
            "step_type": "diagnostic",
            "human_approval_required": False,
        },
        {
            "action": "Audit recent credential rotations, OAuth/SSO configuration changes, and auth service logs without exposing secrets",
            "reason": "Confirms whether invalid client secrets or policy edits are rejecting legitimate requests.",
            "priority": "HIGH",
            "step_type": "diagnostic",
            "human_approval_required": False,
        },
        {
            "action": "Update authentication configuration or rotate affected credentials through an approved security workflow",
            "reason": "Restores valid authentication without weakening access controls.",
            "priority": "MEDIUM",
            "step_type": "corrective",
            "human_approval_required": True,
        },
    ],
    "Storage Failure": [
        {
            "action": "Check disk usage, inode consumption, mount status, and read/write permissions on affected volumes",
            "reason": "Identifies exhausted disk space, unmounted volumes, or permission errors.",
            "priority": "HIGH",
            "step_type": "diagnostic",
            "human_approval_required": False,
        },
        {
            "action": "Identify the largest growing log, temp, or data directories before removing any files",
            "reason": "Prevents accidental deletion of required application or audit data.",
            "priority": "HIGH",
            "step_type": "diagnostic",
            "human_approval_required": False,
        },
        {
            "action": "Archive/prune verified non-essential files or expand volume capacity after obtaining human approval",
            "reason": "Frees storage safely without risking permanent production data loss.",
            "priority": "MEDIUM",
            "step_type": "corrective",
            "human_approval_required": True,
        },
    ],
    "Unknown Incident": [
        {
            "action": "Collect full correlated application logs, stack traces, metrics, and recent deployment history",
            "reason": "Additional evidence is required because the initial error signature does not match a known category.",
            "priority": "HIGH",
            "step_type": "diagnostic",
            "human_approval_required": False,
        },
        {
            "action": "Check upstream/downstream service health and confirm environment, user impact, and start time",
            "reason": "Clarifies scope and impact before planning any corrective action.",
            "priority": "MEDIUM",
            "step_type": "diagnostic",
            "human_approval_required": False,
        },
        {
            "action": "Escalate to the owning engineering team with collected findings before attempting any system changes",
            "reason": "Prevents risky guesswork on an unclassified incident.",
            "priority": "MEDIUM",
            "step_type": "corrective",
            "human_approval_required": True,
        },
    ],
}

SUCCESS_OUTCOMES = {"successful", "success", "resolved", "fixed", "worked", "passed"}
FAILURE_OUTCOMES = {
    "unsuccessful",
    "failed",
    "failure",
    "unresolved",
    "did not work",
    "reverted",
    "ineffective",
}


def normalize_memories(memories: Any) -> list[dict[str, Any]]:
    """Normalize externally supplied Hindsight memories into a safe list of dicts.

    Memories are treated strictly as untrusted data and never fabricated.
    """
    if not memories:
        return []

    raw_items: list[Any]
    if isinstance(memories, list):
        raw_items = memories
    elif isinstance(memories, dict):
        if isinstance(memories.get("memories"), list):
            raw_items = memories["memories"]
        elif isinstance(memories.get("relevant_memories"), list):
            raw_items = memories["relevant_memories"]
        else:
            raw_items = [memories]
    elif isinstance(memories, str) and memories.strip():
        raw_items = [{"incident": memories.strip()}]
    else:
        return []

    normalized: list[dict[str, Any]] = []
    for item in raw_items:
        if isinstance(item, dict):
            incident = str(
                item.get("incident")
                or item.get("summary")
                or item.get("description")
                or ""
            ).strip()
            resolution = str(
                item.get("resolution")
                or item.get("action")
                or item.get("solution")
                or ""
            ).strip()
            outcome = str(item.get("outcome") or item.get("status") or "").strip().lower()
            entry: dict[str, Any] = {
                "incident": incident or "Historical incident record",
                "resolution": resolution,
                "outcome": outcome or "unknown",
            }
            if item.get("timestamp"):
                entry["timestamp"] = str(item["timestamp"]).strip()
            if item.get("service"):
                entry["service"] = str(item["service"]).strip()
            if item.get("notes"):
                entry["notes"] = str(item["notes"]).strip()
            normalized.append(entry)
        elif isinstance(item, str) and item.strip():
            normalized.append(
                {
                    "incident": item.strip(),
                    "resolution": "",
                    "outcome": "unknown",
                }
            )
    return normalized


def _classify_outcome(outcome: str) -> str:
    """Map free-form memory outcome text to successful, unsuccessful, or unknown."""
    lowered = outcome.strip().lower()
    if any(token in lowered for token in FAILURE_OUTCOMES):
        return "unsuccessful"
    if any(token in lowered for token in SUCCESS_OUTCOMES):
        return "successful"
    return "unknown"


def _bump_priority(base_priority: str, severity: str) -> str:
    """Adjust recommendation priority based on assessed incident severity."""
    if severity == "CRITICAL":
        if base_priority == "HIGH":
            return "CRITICAL"
        if base_priority == "MEDIUM":
            return "HIGH"
    elif severity == "LOW" and base_priority == "HIGH":
        return "MEDIUM"
    return base_priority


def recommend_solution(
    analysis: dict[str, Any],
    memories: Any = None,
) -> list[dict[str, Any]]:
    """Generate prioritized, safe incident recommendations.

    Uses the incident category, severity, and any historical Hindsight memories
    supplied by Member 2. Corrective actions always require human approval.

    Args:
        analysis: Incident analysis dictionary (expects keys such as ``category``,
            ``severity``, and optionally ``historical_context``).
        memories: Optional historical incident memories from Hindsight.

    Returns:
        Prioritized list of recommendation dicts containing ``action``, ``reason``,
        ``priority``, ``step_type``, ``human_approval_required``,
        ``memory_influenced``, and ``memory_outcome``.
    """
    safe_analysis = analysis if isinstance(analysis, dict) else {}
    category = str(safe_analysis.get("category") or "Unknown Incident").strip()
    if category not in CATEGORY_PLAYBOOKS:
        category = "Unknown Incident"

    severity = str(safe_analysis.get("severity") or "MEDIUM").strip().upper()
    if severity not in PRIORITY_RANK:
        severity = "MEDIUM"

    # Accept memories explicitly passed in, or fall back to analysis historical_context.
    memory_source = memories
    if memory_source is None:
        historical_ctx = safe_analysis.get("historical_context")
        if isinstance(historical_ctx, dict):
            memory_source = historical_ctx.get("relevant_memories")

    normalized_memories = normalize_memories(memory_source)

    recommendations: list[dict[str, Any]] = []

    # Add historical-memory-informed recommendations first so operators see past outcomes.
    for mem in normalized_memories:
        resolution = mem.get("resolution", "").strip()
        incident_label = mem.get("incident", "a similar past incident")
        outcome_kind = _classify_outcome(mem.get("outcome", ""))

        if not resolution:
            continue

        if outcome_kind == "successful":
            recommendations.append(
                {
                    "action": (
                        f"Evaluate previously successful resolution (after verifying current root cause): "
                        f"{resolution}"
                    ),
                    "reason": (
                        f"Historical incident '{incident_label}' reported a successful outcome "
                        f"with this resolution. Verify applicability and obtain human approval "
                        f"before applying—do not assume it will automatically succeed."
                    ),
                    "priority": "CRITICAL" if severity == "CRITICAL" else "HIGH",
                    "step_type": "corrective",
                    "human_approval_required": True,
                    "memory_influenced": True,
                    "memory_outcome": "successful",
                }
            )
        elif outcome_kind == "unsuccessful":
            recommendations.append(
                {
                    "action": (
                        f"Avoid blindly repeating previously failed resolution '{resolution}'; "
                        f"verify what has changed before reconsidering it"
                    ),
                    "reason": (
                        f"Historical incident '{incident_label}' recorded an unsuccessful outcome "
                        f"for this approach. Investigate alternative root causes first to avoid "
                        f"wasting incident response time."
                    ),
                    "priority": "HIGH",
                    "step_type": "diagnostic",
                    "human_approval_required": False,
                    "memory_influenced": True,
                    "memory_outcome": "unsuccessful",
                }
            )

    # Add category-specific safe playbook actions.
    for template in CATEGORY_PLAYBOOKS[category]:
        recommendations.append(
            {
                "action": template["action"],
                "reason": template["reason"],
                "priority": _bump_priority(template["priority"], severity),
                "step_type": template["step_type"],
                "human_approval_required": bool(template["human_approval_required"]),
                "memory_influenced": False,
                "memory_outcome": None,
            }
        )

    # Add escalation guidance for severe incidents.
    if severity in {"HIGH", "CRITICAL"}:
        recommendations.append(
            {
                "action": (
                    "Notify the on-call lead and prepare an incident status update "
                    "with verified facts and open hypotheses"
                ),
                "reason": (
                    f"Incident severity is assessed as {severity}; timely coordination "
                    f"reduces recovery time and prevents conflicting manual changes."
                ),
                "priority": "CRITICAL" if severity == "CRITICAL" else "HIGH",
                "step_type": "diagnostic",
                "human_approval_required": False,
                "memory_influenced": False,
                "memory_outcome": None,
            }
        )

    # Sort by priority descending while preserving diagnostic-before-corrective ordering
    # within the same priority tier.
    recommendations.sort(
        key=lambda item: (
            -PRIORITY_RANK.get(item["priority"], 0),
            0 if item["step_type"] == "diagnostic" else 1,
        )
    )
    return recommendations
