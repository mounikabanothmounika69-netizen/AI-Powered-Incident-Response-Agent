from detection.detector import detect_incident
from analysis.analyzer import analyze_incident
from response.responder import recommend_response
from database.db import save_incident

print("====================================")
print("   AI-POWERED INCIDENT RESPONSE AGENT")
print("====================================")

print("\nEnter a security event to analyze.")
log = input("\nSecurity Event: ")

if log.strip():
    detection = detect_incident(log)
    analysis = analyze_incident(log)
    recommendation = recommend_response(analysis)

    print("\n========== INCIDENT REPORT ==========")
    print("Detection:", detection)
    print("Analysis:", analysis)
    print("Recommended Response:", recommendation)

    if detection == "Security Incident Detected":
        save_incident(log, analysis)
    else:
        print("\nNo known security incident detected.")

    print("\nIncident processing completed!")
else:
    print("Please enter a security event.")