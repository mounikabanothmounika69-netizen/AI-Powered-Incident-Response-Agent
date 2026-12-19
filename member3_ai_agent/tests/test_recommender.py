"""Unit tests for recommender.recommend_solution."""

from member3_ai_agent.recommender import recommend_solution


def test_recommendations_without_memories() -> None:
    recs = recommend_solution(
        {"category": "Database Failure", "severity": "HIGH"},
        memories=None,
    )
    assert len(recs) >= 3
    assert any(r["step_type"] == "diagnostic" for r in recs)
    assert any(r["step_type"] == "corrective" for r in recs)
    for rec in recs:
        assert rec["action"]
        assert rec["reason"]
        assert rec["priority"] in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
        if rec["step_type"] == "corrective":
            assert rec["human_approval_required"] is True


def test_previous_successful_resolution_is_referenced_safely() -> None:
    memories = [
        {
            "incident": "Database connection failure",
            "resolution": "Connection pool configuration adjusted",
            "outcome": "successful",
        }
    ]
    recs = recommend_solution(
        {"category": "Database Failure", "severity": "HIGH"},
        memories=memories,
    )
    mem_recs = [r for r in recs if r["memory_influenced"]]
    assert len(mem_recs) == 1
    assert mem_recs[0]["memory_outcome"] == "successful"
    assert "Connection pool configuration adjusted" in mem_recs[0]["action"]
    assert mem_recs[0]["human_approval_required"] is True


def test_previous_unsuccessful_resolution_warns_against_repeating() -> None:
    memories = [
        {
            "incident": "HTTP 500 API failure",
            "resolution": "Restarted API container without checking upstream DB",
            "outcome": "unsuccessful",
        }
    ]
    recs = recommend_solution(
        {"category": "API Failure", "severity": "HIGH"},
        memories=memories,
    )
    mem_recs = [r for r in recs if r["memory_influenced"]]
    assert len(mem_recs) == 1
    assert mem_recs[0]["memory_outcome"] == "unsuccessful"
    assert "avoid" in mem_recs[0]["action"].lower()
    assert "Restarted API container without checking upstream DB" in mem_recs[0]["action"]


def test_priority_ordering_and_critical_escalation() -> None:
    recs = recommend_solution(
        {"category": "Network Failure", "severity": "CRITICAL"},
        memories=[],
    )
    rank = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1}
    ranks = [rank[r["priority"]] for r in recs]
    assert ranks == sorted(ranks, reverse=True)
    assert recs[0]["priority"] == "CRITICAL"


def test_unknown_incident_recommendations() -> None:
    recs = recommend_solution({"category": "Unknown Incident", "severity": "LOW"})
    assert len(recs) >= 2
    assert any(r["human_approval_required"] is True for r in recs if r["step_type"] == "corrective")
