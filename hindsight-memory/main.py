"""
#store_memory.py
from hindsight_connection import client, BANK_ID

try:
    result = client.recall(
        bank_id=BANK_ID,
        query="Database connection timeout in Payment Service. Database connection pool exhausted."
    )

    print("\nRECALL RESULTS:")
    print(result)

finally:
    client.close()
    """
"""
#retrieval_memory.py
from retrieve_memory import retrieve_similar_incidents
from hindsight_connection import client


try:
    retrieve_similar_incidents(
        "Payment service is experiencing database connection timeout errors"
    )

finally:
    client.close()
    """

"""
from feedback_memory import store_engineer_feedback
from hindsight_connection import client

try:
    store_engineer_feedback(
        incident_id="INC001",
        engineer_feedback="Increasing the database connection pool fixed the timeout issue.",
        actual_outcome="Payment Service returned to normal operation.",
        confirmed_root_cause="Database connection pool exhaustion",
        resolution_effective="Yes"
    )

finally:
    client.close()
    """
"""
#reflect_memory
from reflect_memory import analyze_incident_patterns
from hindsight_connection import client

try:
    analyze_incident_patterns()

finally:
    client.close()
"""



from memory_service import get_incident_context
from hindsight_connection import client

try:
    problem = "Payment Service database connection timeout"

    memories = get_incident_context(problem)

    print("\nMEMORY CONTEXT FOR AI ANALYZER:")

    for memory in memories:
        print("-", memory)

finally:
    client.close()
