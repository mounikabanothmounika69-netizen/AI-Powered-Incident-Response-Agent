def recommend_response(incident):
    if "login" in incident.lower():
        return "Review login activity and secure the account."

    elif "malware" in incident.lower():
        return "Isolate the affected test system and investigate."

    elif "suspicious" in incident.lower():
        return "Review the event and verify its source."

    else:
        return "Collect more information for investigation."