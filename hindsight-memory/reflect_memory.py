
from hindsight_connection import client, BANK_ID


def analyze_incident_patterns():

    try:
        result = client.reflect(
            bank_id=BANK_ID,
            query=(
                "Analyze previous incident records. "
                "Identify recurring technical problems, "
                "confirmed root causes, successful resolutions, "
                "and runbooks that worked. "
                "Clearly distinguish confirmed engineer feedback "
                "from unverified AI suggestions."
            ),
            budget="low",
            tags=["incident-response"],
            include_facts=True
        )

        print("\nINCIDENT PATTERN ANALYSIS:")
        print(result)

        return result

    except Exception as e:
        print("Error analyzing incident patterns:", e)
        return None
