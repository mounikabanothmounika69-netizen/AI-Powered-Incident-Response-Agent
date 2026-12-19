
from hindsight_connection import client, BANK_ID



def get_incident_context(problem):
    """Retrieve previous incidents related to a new problem."""

    result = client.recall(
        bank_id=BANK_ID,
        query=problem
    )

    memories = []
    seen = set()

    for memory in result.results:
        text = memory.text.strip()

        if text and text not in seen:
            memories.append(text)
            seen.add(text)

    return memories



def save_incident(
    incident_id,
    service,
    problem,
    ai_suggested_cause,
    confirmed_root_cause,
    resolution,
    runbook,
    status
):
    """Store a resolved incident."""

    from store_memory import store_incident

    return store_incident(
        incident_id,
        service,
        problem,
        ai_suggested_cause,
        confirmed_root_cause,
        resolution,
        runbook,
        status
    )


def save_engineer_feedback(
    incident_id,
    engineer_feedback,
    actual_outcome,
    confirmed_root_cause,
    resolution_effective
):
    """Store engineer-confirmed feedback."""

    from feedback_memory import store_engineer_feedback

    return store_engineer_feedback(
        incident_id,
        engineer_feedback,
        actual_outcome,
        confirmed_root_cause,
        resolution_effective
    )


def get_incident_patterns():
    """Analyze recurring incident patterns."""

    from reflect_memory import analyze_incident_patterns

    return analyze_incident_patterns()
