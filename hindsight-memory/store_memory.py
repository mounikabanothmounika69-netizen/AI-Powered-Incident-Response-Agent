
from hindsight_connection import client, BANK_ID


def store_incident(
    incident_id,
    service,
    problem,
    ai_suggested_cause,
    confirmed_root_cause,
    resolution,
    runbook,
    status
):
    content = f"""
INCIDENT DETAILS

Incident ID: {incident_id}
Service: {service}
Problem: {problem}

AI-Suggested Root Cause (Unverified):
{ai_suggested_cause}

Engineer-Confirmed Root Cause:
{confirmed_root_cause}

Confirmed Resolution:
{resolution}

Runbook Used:
{runbook}

Incident Status:
{status}
"""

    try:
        result = client.retain(
            bank_id=BANK_ID,
            content=content,
            context="Incident response and post-mortem",
            document_id=incident_id,
            metadata={
                "incident_id": incident_id,
                "service": service,
                "status": status
            },
            tags=["incident-response", "postmortem", service]
        )

        print("Incident memory stored successfully!")
        print("Incident ID:", incident_id)
        print("Result:", result)

        return result

    except Exception as e:
        print("Error storing incident:", e)
        return None
