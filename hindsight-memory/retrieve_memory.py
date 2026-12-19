
from hindsight_connection import client, BANK_ID


def retrieve_similar_incidents(problem):

    try:
        result = client.recall(
            bank_id=BANK_ID,
            query=problem
        )

        print("\nSIMILAR INCIDENTS FOUND:")

        if not result.results:
            print("No previous incidents found.")
            return []

        for index, memory in enumerate(result.results, start=1):
            print(f"\nIncident Memory {index}:")
            print(memory.text)

        return result.results

    except Exception as e:
        print("Error retrieving incidents:", e)
        return []
