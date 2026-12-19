
from hindsight_connection import client, BANK_ID


def store_engineer_feedback(
    incident_id,
    engineer_feedback,
    actual_outcome,
    confirmed_root_cause,
    resolution_effective
):

    content = f"""
ENGINEER FEEDBACK

Incident ID: {incident_id}

Engineer Feedback:
{engineer_feedback}

Actual Outcome:
{actual_outcome}

Engineer-Confirmed Root Cause:
{confirmed_root_cause}

Was the Resolution Effective?
{resolution_effective}

This information was confirmed by an engineer.
"""

    try:
        result = client.retain(
            bank_id=BANK_ID,
            content=content,
            context="Engineer-confirmed incident feedback",
            document_id=f"{incident_id}-feedback",
            metadata={
                "incident_id": incident_id,
                "feedback_type": "engineer_confirmed",
                "resolution_effective": resolution_effective
            },
            tags=[
                "engineer-feedback",
                "confirmed-outcome",
                "incident-response"
            ]
        )

        print("Engineer feedback stored successfully!")
        print("Incident ID:", incident_id)

        return result

    except Exception as e:
        print("Error storing feedback:", e)
        return None
