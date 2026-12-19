
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))

from memory_service import get_incident_patterns
from hindsight_connection import client


def test_reflection():
    try:
        print("\n========== INCIDENT PATTERN ANALYSIS ==========")

        result = get_incident_patterns()

        if result:
            print("\nHINDSIGHT REFLECTION RESULT:")
            print(result)
            print("\nReflection test completed successfully!")
        else:
            print("\nNo reflection result returned.")

    except Exception as error:
        print("Error:", error)

    finally:
        client.close()


if __name__ == "__main__":
    test_reflection()
