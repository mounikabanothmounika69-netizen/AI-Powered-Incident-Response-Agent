import streamlit as st
import pandas as pd
import os
from datetime import datetime

st.set_page_config(
    page_title="AI Incident Response Agent",
    page_icon="🛡️",
    layout="wide"
)

st.title("🛡️ AI-Powered Incident Response Agent")
st.subheader("Cybersecurity Monitoring Dashboard")

st.divider()

# Incident detection rules
INCIDENTS = {
    "Brute Force Attack": {
        "keywords": ["failed login", "multiple login", "brute force"],
        "severity": "High",
        "risk_score": 75,
        "recommendation": "Block suspicious login attempts, enable account lockout and reset affected passwords."
    },
    "Unauthorized Access": {
        "keywords": ["unauthorized access", "unauthorized login", "unknown access"],
        "severity": "Critical",
        "risk_score": 95,
        "recommendation": "Restrict unauthorized access, review account permissions and investigate access logs."
    },
    "Malware Detection": {
        "keywords": ["malware", "virus", "trojan", "ransomware"],
        "severity": "Critical",
        "risk_score": 100,
        "recommendation": "Isolate the affected system, scan for malware and remove malicious files."
    },
    "Suspicious Activity": {
        "keywords": ["suspicious activity", "unusual activity", "unusual traffic"],
        "severity": "High",
        "risk_score": 80,
        "recommendation": "Monitor network activity and investigate suspicious behavior."
    }
}

st.header("Incident Analysis")

log = st.text_area(
    "Enter Security Event",
    placeholder="Example: Failed login attempt from unknown IP"
)

if st.button("Analyze Incident"):

    if log.strip():

        detected_incident = None

        for incident_name, details in INCIDENTS.items():
            if any(word in log.lower() for word in details["keywords"]):
                detected_incident = incident_name
                break

        if detected_incident:

            details = INCIDENTS[detected_incident]

            st.error("🚨 Security Incident Detected!")

            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric("Incident Type", detected_incident)

            with col2:
                st.metric("Risk Score", f'{details["risk_score"]}/100')

            with col3:
                st.metric("Severity", details["severity"])

            st.subheader("Incident Analysis")
            st.write("Security event:", log)
            st.write("Analysis: Suspicious security activity detected.")

            st.subheader("Recommended Response")
            st.info(details["recommendation"])

            # Save incident report
            report = {
                "Date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "Incident": detected_incident,
                "Severity": details["severity"],
                "Risk Score": details["risk_score"],
                "Message": log,
                "Recommendation": details["recommendation"]
            }

            file_path = os.path.join(
                os.getcwd(), "incidents.csv"
            )

            new_df = pd.DataFrame([report])

            if os.path.exists(file_path):
                new_df.to_csv(
                    file_path,
                    mode="a",
                    header=False,
                    index=False
                )
            else:
                new_df.to_csv(file_path, index=False)

            st.success("Incident report saved successfully!")

        else:
            st.success("No known security incident detected.")
            st.info("The entered event does not match the current detection rules.")

    else:
        st.warning("Please enter a security event.")

st.divider()

# Incident Reports
st.header("📊 Incident Reports")

file_path = os.path.join(os.getcwd(), "incidents.csv")

if os.path.exists(file_path):

    df = pd.read_csv(file_path)

    st.dataframe(df, use_container_width=True)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Incidents", len(df))

    with col2:
        st.metric(
            "Critical Incidents",
            len(df[df["Severity"] == "Critical"])
        )

    with col3:
        st.metric(
            "High Risk Incidents",
            len(df[df["Severity"] == "High"])
        )

    csv = df.to_csv(index=False).encode("utf-8")

    st.download_button(
        "Download Incident Reports",
        data=csv,
        file_name="incident_reports.csv",
        mime="text/csv"
    )

else:
    st.info("No incident reports available yet.")