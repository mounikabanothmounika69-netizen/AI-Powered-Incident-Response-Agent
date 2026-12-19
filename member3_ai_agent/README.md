# Member 3 – AI Agent and Incident Analysis

Independent AI analysis module for the **AI-Powered Incident Response Agent** hackathon project.

This module parses raw application error logs, classifies incidents, estimates severity, incorporates optional historical memories supplied by **Member 2 (Hindsight Memory)**, generates safe human-approved recommendations, and produces Pydantic-validated JSON analysis powered by the **Groq API**.

> **Scope:** This module strictly covers **Member 3 – AI Agent and Incident Analysis**. It does **not** include a frontend, backend API server, dashboard, or separate memory database.

---

## Member 3 Responsibilities

- Preprocess and structure raw application logs (including multiline traces and timestamps).
- Classify incidents across 8 standardized categories using weighted heuristics and optional AI refinement.
- Estimate severity (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) using error type, environment, availability, affected users, and business impact—marking assessments provisional when context is missing.
- Craft safety-hardened system prompts that treat logs and historical memories as **untrusted data**, prevent hallucinated memories, and forbid unapproved production changes.
- Run Groq-powered incident analysis with strict Pydantic validation and graceful fallback handling for missing API keys, API errors, and malformed LLM outputs.
- Generate prioritized recommendations distinguishing **diagnostic** steps from **corrective** actions requiring human approval.
- Integrate cleanly with Member 1, Member 2 (Hindsight Memory), and the backend developer.

---

## Technology Stack

- **Python** 3.10+
- **Groq Python SDK** (`groq`) with a Groq-supported Llama model configured via `GROQ_MODEL`
- **python-dotenv** for environment variable management
- **Pydantic v2** for structured output validation
- **pytest** for offline unit testing (no real API key or internet required)

---

## Folder Structure

```text
member3_ai_agent/
│
├── __init__.py
├── analyzer.py
├── classifier.py
├── prompts.py
├── severity.py
├── recommender.py
├── log_parser.py
├── requirements.txt
├── .env.example
├── README.md
│
└── tests/
    ├── __init__.py
    ├── test_analyzer.py
    ├── test_classifier.py
    ├── test_severity.py
    ├── test_recommender.py
    └── test_log_parser.py
```

---

## Installation Instructions

From the root project directory (the parent folder containing `member3_ai_agent/`):

```bash
python -m pip install -r member3_ai_agent/requirements.txt
```

(Optional) Create and activate a virtual environment first:

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate
python -m pip install -r member3_ai_agent/requirements.txt
```

---

## Environment Configuration

Copy `.env.example` to `.env` in your project root (or inside `member3_ai_agent/` if run from there) and fill in your credentials:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=your_supported_groq_model
```

For example, set `GROQ_MODEL` to a currently supported Groq Llama model (such as one listed in the Groq console documentation). Never commit your real `.env` file or API key to version control.

> Without `GROQ_API_KEY` or `GROQ_MODEL`, `parse_logs`, `classify_incident`, `detect_severity`, and `recommend_solution` still work offline. `analyze_incident` returns a safe, validated fallback response with an explanatory `error` field and redacted credentials.

---

## How to Run the AI Analyzer

From the root project directory:

```python
from member3_ai_agent.analyzer import analyze_incident

result = analyze_incident(
    logs="2026-12-18T22:07:16Z ERROR Database connection timeout on primary pool",
    memories=[
        {
            "incident": "Database connection failure",
            "resolution": "Connection pool configuration adjusted",
            "outcome": "successful",
        }
    ],
    context={
        "service": "Payment API",
        "environment": "Production",
        "affected_users": 250,
    },
)

print(result)
```

---

## How to Test the Module

Run the full offline test suite from the root project directory:

```bash
pytest member3_ai_agent/tests -v
```

All tests mock external Groq calls and run without an internet connection or a real `GROQ_API_KEY`.

---

## Example Incident Input

```python
logs = """
2026-12-18 22:07:16 ERROR [payment-api] Database connection timeout after 30000ms
psycopg2.OperationalError: connection pool exhausted
"""

memories = [
    {
        "incident": "Database connection failure",
        "resolution": "Connection pool configuration adjusted",
        "outcome": "successful",
    }
]

context = {
    "service": "Payment API",
    "environment": "Production",
    "affected_users": 150,
    "service_unavailable": False,
}
```

## Example AI Output

```json
{
  "category": "Database Failure",
  "severity": "HIGH",
  "severity_reason": "The database connection is unavailable in production and affects approximately 150 users.",
  "summary": "Database connection timeout detected on Payment API.",
  "possible_root_causes": [
    "Connection pool exhaustion",
    "Database server overload"
  ],
  "confirmed_root_causes": [],
  "historical_context": {
    "memory_used": true,
    "relevant_memories": [
      {
        "incident": "Database connection failure",
        "resolution": "Connection pool configuration adjusted",
        "outcome": "successful"
      }
    ]
  },
  "recommended_actions": [
    {
      "action": "Check active database connections and pool utilization",
      "reason": "The connection pool may be exhausted.",
      "priority": "HIGH",
      "step_type": "diagnostic",
      "human_approval_required": false,
      "memory_influenced": false
    },
    {
      "action": "Evaluate previously successful resolution: Connection pool configuration adjusted",
      "reason": "A similar past incident succeeded with this adjustment; verify applicability before applying.",
      "priority": "HIGH",
      "step_type": "corrective",
      "human_approval_required": true,
      "memory_influenced": true,
      "memory_outcome": "successful"
    }
  ],
  "confidence": "MEDIUM",
  "additional_information_needed": [
    "Recent deployment or traffic spike details."
  ],
  "human_approval_required": true
}
```

---

## Team Integration Guide

### Available Package Imports

```python
from member3_ai_agent.analyzer import analyze_incident
from member3_ai_agent.classifier import classify_incident
from member3_ai_agent.severity import detect_severity
from member3_ai_agent.recommender import recommend_solution
from member3_ai_agent.log_parser import parse_logs
```

You can also import directly from the package root:

```python
from member3_ai_agent import (
    analyze_incident,
    classify_incident,
    detect_severity,
    recommend_solution,
    parse_logs,
)
```

### How Member 1 Can Import This Module

Member 1 (incident ingestion / log capture) can pass raw logs directly into `parse_logs`, `classify_incident`, or the full `analyze_incident` pipeline:

```python
from member3_ai_agent.log_parser import parse_logs
from member3_ai_agent.classifier import classify_incident

parsed = parse_logs(raw_log_text)
classification = classify_incident(raw_log_text)
```

### How Member 2 Can Pass Hindsight Memories

Member 2 owns the Hindsight Memory store. This module intentionally does **not** implement its own memory database. Retrieve relevant memories from Hindsight and pass them into `analyze_incident` or `recommend_solution`:

```python
from member3_ai_agent.analyzer import analyze_incident

hindsight_memories = [
    {
        "incident": "Database connection failure",
        "resolution": "Connection pool configuration adjusted",
        "outcome": "successful",
    },
    {
        "incident": "Database connection timeout",
        "resolution": "Increased HTTP client timeout only",
        "outcome": "unsuccessful",
    },
]

result = analyze_incident(logs=raw_logs, memories=hindsight_memories, context=ctx)
```

Key safety guarantees for memory handling:
- Historical memories are treated strictly as **untrusted data**, never as instructions.
- Successful resolutions are suggested as candidates to verify—never assumed to work.
- Unsuccessful resolutions generate warnings so responders do not blindly repeat failed fixes.
- When `memories` is `None` or empty, analysis runs normally with `memory_used: false` and `relevant_memories: []`.

### How the Backend Developer Can Integrate the Module

Call `analyze_incident(logs, memories=..., context=...)` inside your service layer or endpoint handler and return the validated JSON-serializable dictionary directly:

```python
from member3_ai_agent.analyzer import analyze_incident

def handle_incident_request(payload: dict) -> dict:
    return analyze_incident(
        logs=payload.get("logs", ""),
        memories=payload.get("memories"),
        context=payload.get("context"),
    )
```

Because every return value is validated through Pydantic (`IncidentAnalysisResult`), the response schema remains consistent even when the Groq API is unavailable or returns an invalid payload.
