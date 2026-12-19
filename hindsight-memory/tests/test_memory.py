
import json
import sys
from pathlib import Path

# Get the main project directory
PROJECT_DIR = Path(__file__).resolve().parent.parent

# Add the main project directory to Python's search path
sys.path.insert(0, str(PROJECT_DIR))

from memory_service import get_incident_context
from hindsight_connection import client


def test_memory():
    try:
        # Step 1: Locate the JSON file
        json_file = PROJECT_DIR / "data" / "sample_incidents.json"

        # Step 2: Read incident details
        with open(json_file, "r", encoding="utf-8") as file:
            incident = json.load(file)

        print("\n========== NEW INCIDENT DETAILS ==========")
        print("Incident ID:", incident["incident_id"])
        print("Service:", incident["service"])
        print("Problem:", incident["problem"])
        print("Status:", incident["status"])

        # Step 3: Retrieve similar incidents from Hindsight
        print("\n========== RETRIEVING PAST INCIDENTS ==========")

        memories = get_incident_context(incident["problem"])

        # Step 4: Display retrieved memories
        print("\n========== PREVIOUS INCIDENT MEMORIES ==========")

        if memories:
            for index, memory in enumerate(memories, start=1):
                print(f"\nMemory {index}:")
                print(memory)
        else:
            print("No previous incident memories found.")

        print("\n========== TEST COMPLETED ==========")

    except FileNotFoundError:
        print("ERROR: sample_incidents.json not found.")
        print("Expected location:", PROJECT_DIR)

    except json.JSONDecodeError:
        print("ERROR: Invalid JSON format in sample_incident.json.")

    except Exception as error:
        print("ERROR:", error)

    finally:
        client.close()


if __name__ == "__main__":
    test_memory()
