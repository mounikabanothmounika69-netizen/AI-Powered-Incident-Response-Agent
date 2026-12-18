def analyze_incidents(incidents):

    analyzed_results = []

    for incident in incidents:

        severity = incident["severity"]

        if severity == "Critical":
            risk_score = 100
            analysis = "Immediate security attention required."

        elif severity == "High":
            risk_score = 75
            analysis = "High risk activity detected. Investigate immediately."

        elif severity == "Medium":
            risk_score = 50
            analysis = "Suspicious activity detected. Monitor carefully."

        else:
            risk_score = 20
            analysis = "Low risk activity."

        result = incident.copy()

        result["risk_score"] = risk_score
        result["analysis"] = analysis

        analyzed_results.append(result)

    return analyzed_results