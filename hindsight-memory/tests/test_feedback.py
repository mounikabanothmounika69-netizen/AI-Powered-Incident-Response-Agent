
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))

from memory_service import save_engineer_feedback
from hindsight_connection import client


def test_feedback():
    try:
        result = save_engineer_feedback(
            incident_id="INC002",
            engineer_feedback=(
                "Increasing the database connection pool "
                "resolved the timeout issue."
            ),
            actual_outcome=(
                "Payment Service returned to normal operation."
            ),
            confirmed_root_cause=(
                "Database connection pool exhaustion."
            ),
            resolution_effective="Yes"
        )

        if result is not None:
            print("\nEngineer feedback test completed!")
        else:
            print("\nFeedback storage failed.")

    except Exception as error:
        print("Error:", error)

    finally:
        client.close()


if __name__ == "__main__":
    test_feedback()
