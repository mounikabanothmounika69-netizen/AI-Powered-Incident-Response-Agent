def detect_incidents(logs):

    incidents = []

    for log in logs:

        message = log.get("message", "").lower()

        incident = None
        severity = None

        if "failed login" in message:
            incident = "Brute Force Attack"
            severity = "High"

        elif "unauthorized access" in message:
            incident = "Unauthorized Access"
            severity = "Critical"

        elif "malware" in message:
            incident = "Malware Detection"
            severity = "Critical"

        elif "suspicious network" in message:
            incident = "Suspicious Network Activity"
            severity = "Medium"

        if incident:

            incidents.append({
                "incident": incident,
                "severity": severity,
                "message": log.get("message", ""),
                "source_ip": log.get("source_ip", "Unknown")
            })

    return incidents


if __name__ == "__main__":

    sample_logs = [
        {"message": "Failed login attempt",
         "source_ip": "192.168.1.10"},

        {"message": "Unauthorized access detected",
         "source_ip": "192.168.1.20"},

        {"message": "Malware detected in system",
         "source_ip": "192.168.1.30"},

        {"message": "Normal system activity",
         "source_ip": "192.168.1.40"}
    ]

    results = detect_incidents(sample_logs)

    print("AI INCIDENT RESPONSE AGENT")
    print("--------------------------")

    for result in results:
        print(result)