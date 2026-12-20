import streamlit as st

from detection.detector import detect_incidents
from analysis.analyzer import analyze_incidents
from response.responder import recommend_response
from database.db import save_incident

st.set_page_config(
    page_title="AI Incident Response Agent",
    page_icon="🛡️",
    layout="wide"
)

st.title("🛡️ AI-Powered Incident Response Agent")
st.subheader("Cybersecurity Monitoring Dashboard")

st.divider()

st.header("Incident Analysis")

log = st.text_area(
    "Enter Security Event",
    placeholder="Example: Failed login attempt from unknown IP"
)

if st.button("Analyze Incident"):

    if log.strip():

        logs = [{
            "message": log,
            "source_ip": "Unknown"
        }]

        detected = detect_incidents(logs)

        if detected:

            analysis_results = analyze_incidents(detected)
            analysis = analysis_results[0]

            recommendation = recommend_response(log)

            st.error("🚨 Security Incident Detected!")

            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric("Incident Type", analysis["incident"])

            with col2:
                st.metric("Severity", analysis["severity"])

            with col3:
                st.metric("Risk Score", analysis["risk_score"])

            st.subheader("Incident Analysis")
            st.write(analysis["analysis"])

            st.subheader("Recommended Response")
            st.info(recommendation)

            save_incident(log, analysis, recommendation)

            st.success("Incident saved successfully!")

        else:
            st.success("No known security incident detected.")

    else:
        st.warning("Please enter a security event.")

st.divider()

st.header("📊 Incident Response Dashboard")
st.write(
    "Use the incident analysis section to detect "
    "and investigate security events."
)