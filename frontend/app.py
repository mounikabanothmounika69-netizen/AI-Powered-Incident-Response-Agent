import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta

# -------------------- PAGE CONFIG --------------------
st.set_page_config(
    page_title="Incident Management",
    page_icon="🟣",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_URL = "http://127.0.0.1:8000"

# -------------------- THEME / CSS --------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
    color-scheme: light !important;
}
:root {
    color-scheme: light !important;
}
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
    background: #f4f6fb !important;
    color: #243b53 !important;
}
[data-testid="stHeader"] {
    background: #f4f6fb !important;
}
.block-container {
    padding-top: 3rem !important;
    padding-bottom: 2rem !important;
    max-width: 1500px;
    color: #243b53 !important;
}
.stMarkdown, .stMarkdown p, .stMarkdown span, .stMarkdown li,
.stText, p, label, h1, h2, h3, h4, h5, h6,
[data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] p,
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {
    color: #34465d !important;
}
[data-testid="stAlert"] p {
    color: inherit !important;
}
input, textarea, [data-baseweb="select"] > div,
[data-baseweb="input"] > div, [data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea {
    background-color: #ffffff !important;
    color: #263b53 !important;
    -webkit-text-fill-color: #263b53 !important;
    border-color: #d8deea !important;
}
input::placeholder, textarea::placeholder {
    color: #8996a8 !important;
    -webkit-text-fill-color: #8996a8 !important;
    opacity: 1 !important;
}
[data-baseweb="select"] * {
    color: #263b53 !important;
}
[data-testid="stDataFrame"], [data-testid="stTable"] {
    background: #ffffff !important;
    color: #263b53 !important;
}
[data-testid="stDataFrame"] * {
    color: #263b53 !important;
}
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #6426a5 0%, #51218f 100%);
}
[data-testid="stSidebar"] * {
    color: #ffffff !important;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: #eee5ff !important;
}
.sidebar-brand {
    font-size: 1.35rem;
    font-weight: 800;
    padding: 0.5rem 0 2rem 0;
    color: white;
}
.sidebar-caption {
    color: #d8c4f4 !important;
    font-size: 0.72rem;
    letter-spacing: 1.5px;
    font-weight: 700;
    margin-top: 1.4rem;
}
.main-title {
    font-size: 1.75rem;
    color: #243b53;
    font-weight: 800;
    margin: 0 0 0.1rem 0;
}
.sub-title {
    color: #8190a5;
    font-size: 0.88rem;
    margin-bottom: 1.2rem;
}
.top-card {
    border-radius: 15px;
    padding: 20px 20px 18px 20px;
    min-height: 112px;
    box-shadow: 0 3px 12px rgba(31, 45, 61, 0.07);
    margin-bottom: 0.8rem;
}
.top-card h4 {
    font-size: 0.91rem;
    font-weight: 700;
    margin: 8px 0 0 0;
}
.top-card .small-icon {
    font-size: 1.15rem;
    opacity: .85;
}
.card-teal { background: #087b83; color: white; }
.card-lilac { background: #eadcf2; color: #34465d; }
.card-peach { background: #f4eee9; color: #34465d; }
.card-grey { background: #e8e9ed; color: #34465d; }
.metric-card {
    background: white;
    border-radius: 16px;
    padding: 17px 19px;
    border: 1px solid #edf0f5;
    box-shadow: 0 3px 10px rgba(31,45,61,.06);
    min-height: 112px;
}
.metric-label {
    color: #8190a5;
    font-size: .78rem;
    font-weight: 600;
}
.metric-value {
    color: #263b53;
    font-size: 1.8rem;
    font-weight: 800;
    margin-top: 6px;
}
.metric-note {
    color: #9aa6b5;
    font-size: .72rem;
    margin-top: 2px;
}
.panel {
    background: #ffffff;
    border: 1px solid #edf0f5;
    border-radius: 17px;
    padding: 14px 17px 8px 17px;
    box-shadow: 0 3px 10px rgba(31,45,61,.06);
    margin-bottom: 1rem;
}
.panel-title {
    color: #30465f;
    font-weight: 800;
    font-size: .98rem;
    margin-bottom: 0.25rem;
}
.section-heading {
    color: #2e435c;
    font-size: 1.15rem;
    font-weight: 800;
    margin: 1.1rem 0 .8rem 0;
}
div[data-testid="stForm"] {
    background: white;
    padding: 1.3rem;
    border-radius: 16px;
    border: 1px solid #edf0f5;
}
.stButton > button, .stFormSubmitButton > button {
    background: #6426a5;
    color: white;
    border: 0;
    border-radius: 9px;
    font-weight: 700;
    padding: .55rem 1rem;
}
.stButton > button:hover, .stFormSubmitButton > button:hover {
    background: #51218f;
    color: white;
    border: 0;
}
div[data-testid="stMetric"] {
    background: transparent;
}
[data-testid="stRadio"] label, [data-testid="stCheckbox"] label {
    color: #34465d !important;
}
.stButton > button, .stFormSubmitButton > button {
    color: #ffffff !important;
}
[data-testid="stDataFrame"] {
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)

# -------------------- API HELPERS --------------------
def api_get(path):
    try:
        response = requests.get(f"{API_URL}{path}", timeout=5)
        response.raise_for_status()
        return response.json(), None
    except requests.exceptions.RequestException as exc:
        return None, str(exc)

def api_post(path, payload):
    try:
        response = requests.post(f"{API_URL}{path}", json=payload, timeout=15)
        response.raise_for_status()
        return response.json(), None
    except requests.exceptions.RequestException as exc:
        detail = str(exc)
        try:
            detail = response.json().get("detail", detail)
        except Exception:
            pass
        return None, detail

def load_incidents():
    data, error = api_get("/incidents/")
    if error:
        st.error("Could not connect to the backend. Start FastAPI in the backend folder using: `uvicorn app.main:app --reload`")
        with st.expander("Connection details"):
            st.code(error)
        return []
    return data if isinstance(data, list) else []

def safe_date(value):
    try:
        return pd.to_datetime(value, errors="coerce", utc=True)
    except Exception:
        return pd.NaT

def prepare_data(incidents):
    df = pd.DataFrame(incidents)
    if df.empty:
        return df
    for col in ["service", "description", "environment", "category", "severity", "status"]:
        if col not in df.columns:
            df[col] = ""
        df[col] = df[col].fillna("").astype(str)
    if "created_at" not in df.columns:
        df["created_at"] = None
    df["created_dt"] = df["created_at"].apply(safe_date)
    df["severity_clean"] = df["severity"].str.strip().str.title()
    df["category_clean"] = df["category"].replace("", "Unclassified")
    df["status_clean"] = df["status"].str.strip().str.lower()
    return df

def panel_title(title):
    st.markdown(f'<div class="panel-title">{title}</div>', unsafe_allow_html=True)

# -------------------- SIDEBAR --------------------
with st.sidebar:
    st.markdown('<div class="sidebar-brand">◉  IncidentFlow</div>', unsafe_allow_html=True)
    st.markdown('<div class="sidebar-caption">WORKSPACE</div>', unsafe_allow_html=True)
    page = st.radio(
        "Navigation",
        ["Dashboard", "New Incident", "AI Analysis", "Incident History",
         "Messages", "Reports & Files", "Settings"],
        label_visibility="collapsed"
    )
    st.markdown('<div class="sidebar-caption">MANAGEMENT</div>', unsafe_allow_html=True)
    st.caption("Select any item above to open its page.")
    st.markdown("---")
    st.caption("AI-POWERED INCIDENT RESPONSE")
    health, health_error = api_get("/health")
    if health_error:
        st.markdown("🔴 Backend disconnected")
    else:
        st.markdown("🟢 Backend connected")

# -------------------- LOAD DATA --------------------
incidents = load_incidents()
df = prepare_data(incidents)

# -------------------- HEADER --------------------
left, right = st.columns([4, 1])
with left:
    heading = "Incident Management" if page == "Dashboard" else page
    st.markdown(f'<div class="main-title">{heading}</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Monitor, investigate, and resolve service incidents</div>', unsafe_allow_html=True)
with right:
    search_text = st.text_input("Search", placeholder="Search incidents...", label_visibility="collapsed")

if search_text and not df.empty:
    searchable = df.astype(str).apply(lambda col: col.str.contains(search_text, case=False, na=False))
    df_view = df[searchable.any(axis=1)]
else:
    df_view = df

# -------------------- DASHBOARD --------------------
if page == "Dashboard":
    # Summary shortcut cards inspired by the reference image
    shortcut_cols = st.columns(4)
    shortcuts = [
        ("▣", "Executive Summary", "card-teal"),
        ("▤", "SLO Analysis", "card-lilac"),
        ("◷", "Backlog Analysis", "card-peach"),
        ("▧", "Incident Reports", "card-grey")
    ]
    for col, (symbol, label, css_class) in zip(shortcut_cols, shortcuts):
        with col:
            st.markdown(
                f'<div class="top-card {css_class}"><div class="small-icon">{symbol}</div><h4>{label}</h4></div>',
                unsafe_allow_html=True
            )

    total = len(df)
    resolved = int(df["status_clean"].isin(["resolved"]).sum()) if total else 0
    high = int(df["severity_clean"].eq("High").sum()) if total else 0
    memory_matches = int(df["memory_found"].fillna(False).astype(str).str.lower().isin(["true", "1", "yes"]).sum()) if total and "memory_found" in df.columns else 0

    st.markdown('<div class="section-heading">Incident Overview</div>', unsafe_allow_html=True)
    m1, m2, m3, m4 = st.columns(4)
    metrics = [
        (m1, "TOTAL INCIDENTS", total, "All submitted incidents"),
        (m2, "RESOLVED INCIDENTS", resolved, "Marked resolved by engineers"),
        (m3, "HIGH SEVERITY", high, "Incidents marked High"),
        (m4, "MEMORY MATCHES", memory_matches, "Historical matches recorded")
    ]
    for col, label, value, note in metrics:
        with col:
            st.markdown(
                f'<div class="metric-card"><div class="metric-label">{label}</div>'
                f'<div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>',
                unsafe_allow_html=True
            )

    st.markdown('<div class="section-heading">Incident Analytics</div>', unsafe_allow_html=True)
    row1 = st.columns([1.15, 1.15, .9])
    with row1[0]:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        panel_title("Created Incidents Volume")
        if not df.empty and df["created_dt"].notna().any():
            volume = df.dropna(subset=["created_dt"]).copy()
            volume["date"] = volume["created_dt"].dt.date
            volume = volume.groupby("date").size().reset_index(name="Incidents")
            fig = px.line(volume, x="date", y="Incidents", markers=True)
            fig.update_traces(line=dict(color="#ed1688", width=3), marker=dict(size=6))
            fig.update_layout(height=220, margin=dict(l=5,r=5,t=10,b=5), paper_bgcolor="white", plot_bgcolor="white",
                              xaxis_title=None, yaxis_title=None, showlegend=False, font=dict(color="#718096", size=10))
            fig.update_xaxes(showgrid=False)
            fig.update_yaxes(gridcolor="#edf0f5", rangemode="tozero")
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Incident volume will appear when incidents are submitted.")
        st.markdown('</div>', unsafe_allow_html=True)

    with row1[1]:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        panel_title("Open Incidents By Age")
        if not df.empty:
            open_df = df[~df["status_clean"].isin(["resolved"])]
            if not open_df.empty and open_df["created_dt"].notna().any():
                now = pd.Timestamp.now(tz="UTC")
                age_days = (now - open_df["created_dt"]).dt.total_seconds() / 86400
                buckets = pd.cut(age_days, bins=[-1, 1, 7, 30, float("inf")], labels=["0–1 day", "2–7 days", "8–30 days", "30+ days"])
                age_counts = buckets.value_counts(sort=False).reset_index()
                age_counts.columns = ["Age", "Incidents"]
                fig = px.bar(age_counts, x="Incidents", y="Age", orientation="h", color="Age",
                             color_discrete_sequence=["#12bfd4", "#ed1688", "#4055d6", "#a78bca"])
                fig.update_layout(height=220, margin=dict(l=5,r=5,t=10,b=5), paper_bgcolor="white", plot_bgcolor="white",
                                  showlegend=False, xaxis_title=None, yaxis_title=None, font=dict(color="#718096", size=10))
                fig.update_xaxes(showgrid=False)
                fig.update_yaxes(showgrid=False, categoryorder="array", categoryarray=["0–1 day", "2–7 days", "8–30 days", "30+ days"])
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
            else:
                st.info("No open incidents with date information.")
        else:
            st.info("No incidents yet.")
        st.markdown('</div>', unsafe_allow_html=True)

    with row1[2]:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        panel_title("Daily Update")
        if not df.empty:
            counts = df["severity_clean"].replace("", "Unassigned").value_counts()
            order = ["Critical", "High", "Medium", "Low", "Unassigned"]
            chart_df = pd.DataFrame({"Severity": order, "Incidents": [int(counts.get(x, 0)) for x in order]})
            fig = px.bar(chart_df, x="Severity", y="Incidents", color="Severity",
                         color_discrete_map={"Critical":"#d946ef","High":"#ed1688","Medium":"#12bfd4","Low":"#4055d6","Unassigned":"#b8c0cc"})
            fig.update_layout(height=220, margin=dict(l=0,r=0,t=10,b=0), paper_bgcolor="white", plot_bgcolor="white",
                              showlegend=False, xaxis_title=None, yaxis_title=None, font=dict(color="#718096", size=9))
            fig.update_xaxes(showgrid=False, tickangle=-25)
            fig.update_yaxes(showgrid=False)
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("No severity data yet.")
        st.markdown('</div>', unsafe_allow_html=True)

    row2 = st.columns([1.15, 1.15, .9])
    with row2[0]:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        panel_title("Incidents By Priority")
        if not df.empty:
            priority = df["severity_clean"].replace("", "Unassigned").value_counts().reindex(["High","Medium","Low","Critical","Unassigned"], fill_value=0).reset_index()
            priority.columns = ["Priority", "Incidents"]
            fig = px.bar(priority, x="Priority", y="Incidents", color="Priority",
                         color_discrete_map={"High":"#10bfd5","Medium":"#14b8a6","Low":"#7c3aed","Critical":"#ed1688","Unassigned":"#b8c0cc"})
            fig.update_layout(height=220, margin=dict(l=5,r=5,t=10,b=5), paper_bgcolor="white", plot_bgcolor="white",
                              showlegend=False, xaxis_title=None, yaxis_title=None, font=dict(color="#718096", size=10))
            fig.update_xaxes(showgrid=False)
            fig.update_yaxes(gridcolor="#edf0f5", rangemode="tozero")
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Priority data will appear after AI analysis.")
        st.markdown('</div>', unsafe_allow_html=True)

    with row2[1]:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        panel_title("Problem Related Incidents")
        if not df.empty:
            category = df["category_clean"].replace("", "Unclassified").value_counts().reset_index()
            category.columns = ["Category", "Incidents"]
            fig = px.pie(category, names="Category", values="Incidents", hole=.62,
                         color_discrete_sequence=["#079b91", "#7028b8", "#f2a23a", "#e66aa9", "#53c5d2"])
            fig.update_layout(height=220, margin=dict(l=0,r=0,t=5,b=0), paper_bgcolor="white",
                              showlegend=True, legend=dict(orientation="h", y=-.12, x=.05, font=dict(size=9)),
                              font=dict(color="#718096", size=10))
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Incident categories will appear after analysis.")
        st.markdown('</div>', unsafe_allow_html=True)

    with row2[2]:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        panel_title("% of Incidents Resolved")
        if total:
            percent = round((resolved / total) * 100)
            fig = go.Figure(go.Pie(
                values=[percent, 100-percent], labels=["Resolved", "Remaining"], hole=.78,
                marker=dict(colors=["#079b91", "#edf1f6"]), textinfo="none", sort=False
            ))
            fig.update_layout(height=220, margin=dict(l=0,r=0,t=0,b=0), paper_bgcolor="white",
                              showlegend=False, annotations=[dict(text=f"<b>{percent}%</b>", x=.5, y=.5, font=dict(size=25,color="#263b53"), showarrow=False)])
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
            st.caption(f"{resolved} of {total} incidents marked resolved")
        else:
            st.info("Resolution percentage appears after feedback is submitted.")
        st.markdown('</div>', unsafe_allow_html=True)

# -------------------- NEW INCIDENT --------------------
elif page == "New Incident":
    st.markdown("Submit an incident to store it and begin the investigation workflow.")
    with st.form("new_incident_form", clear_on_submit=True):
        service = st.text_input("Service name *", placeholder="e.g. Payment API")
        description = st.text_area("Incident description *", placeholder="Describe what happened...", height=110)
        logs = st.text_area("Error logs", placeholder="Paste relevant error logs here...", height=130)
        environment = st.selectbox("Environment", ["Development", "Testing", "Staging", "Production"])
        submitted = st.form_submit_button("Submit Incident")
    if submitted:
        if not service.strip() or not description.strip():
            st.error("Please enter both service name and incident description.")
        else:
            result, error = api_post("/incidents/", {
                "service": service.strip(),
                "description": description.strip(),
                "logs": logs.strip() or None,
                "environment": environment
            })
            if error:
                st.error(f"Could not submit incident: {error}")
            else:
                st.success(f"Incident #{result.get('id')} submitted successfully.")
                st.info("The incident is saved. AI analysis and Hindsight memory will appear here after those modules are connected.")
                st.rerun()

# -------------------- AI ANALYSIS --------------------
elif page == "AI Analysis":
    st.markdown("Review the stored incident details and the analysis fields returned by the backend.")
    if df_view.empty:
        st.info("No incidents found. Submit a new incident first.")
    else:
        options = {f"#{int(row['id'])} — {row['service']}": row for _, row in df_view.iterrows() if pd.notna(row.get("id"))}
        selected_label = st.selectbox("Choose an incident", list(options.keys()))
        selected = options[selected_label]
        a, b, c = st.columns(3)
        a.metric("Severity", selected.get("severity") or "Pending")
        b.metric("Category", selected.get("category") or "Pending")
        c.metric("Status", selected.get("status") or "Open")
        st.markdown("#### Incident details")
        st.write(selected.get("description") or "No description provided.")
        st.markdown("#### Root cause")
        st.write(selected.get("root_cause") or "AI analysis has not been connected or run for this incident yet.")
        st.markdown("#### Recommended actions")
        recs = selected.get("recommendation", [])
        if isinstance(recs, str):
            try:
                import json
                recs = json.loads(recs)
            except Exception:
                recs = [recs]
        if recs:
            for item in recs:
                st.markdown(f"- {item}")
        else:
            st.info("No recommendations are available yet.")
        st.markdown("#### Logs")
        st.code(selected.get("logs") or "No logs submitted.", language="text")
        st.caption("AI suggestions must be reviewed and approved by an engineer before any operational action is taken.")

# -------------------- MESSAGES --------------------
elif page == "Messages":
    st.markdown("### Team Messages")
    st.info("The messaging service is not connected yet.")
    st.markdown("Use this page as a team communication space once a messaging backend is added.")
    st.text_area("Write a message", placeholder="Type a message for your incident-response team...")
    st.button("Send Message", disabled=True, help="Messaging functionality will be enabled after a message service is integrated.")

# -------------------- REPORTS & FILES --------------------
elif page == "Reports & Files":
    st.markdown("### Incident Reports & Files")
    st.write("Review and export the incident records currently stored in your backend.")
    if df.empty:
        st.info("No incident records are available to report yet.")
    else:
        report_columns = [c for c in ["id", "service", "description", "category", "severity", "environment", "status", "created_at"] if c in df.columns]
        report_df = df[report_columns].copy()
        st.dataframe(report_df, use_container_width=True, hide_index=True)
        csv_data = report_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Download Incident Report (CSV)",
            data=csv_data,
            file_name="incident_report.csv",
            mime="text/csv"
        )

# -------------------- SETTINGS --------------------
elif page == "Settings":
    st.markdown("### Dashboard Settings")
    st.write("Current backend connection settings.")
    st.text_input("Backend API URL", value=API_URL, disabled=True)
    st.markdown("**Backend status**")
    if health_error:
        st.error("Backend is not reachable.")
        st.caption("Start the backend from the backend folder using: uvicorn app.main:app --reload")
    else:
        st.success("Backend is connected.")
    st.markdown("**Project information**")
    st.write("AI-Powered Incident Response Agent")
    st.caption("AI analysis and Hindsight memory integration are enabled only after their backend modules are connected.")

# -------------------- INCIDENT HISTORY --------------------
elif page == "Incident History":
    st.markdown("Browse incidents and record whether the suggested resolution worked.")
    if df_view.empty:
        st.info("No incident history found.")
    else:
        display_cols = [c for c in ["id", "service", "category", "severity", "environment", "status", "created_at"] if c in df_view.columns]
        st.dataframe(df_view[display_cols].sort_values("id", ascending=False), use_container_width=True, hide_index=True)
        st.markdown("#### Submit resolution feedback")
        incident_ids = df_view["id"].dropna().astype(int).tolist() if "id" in df_view.columns else []
        if incident_ids:
            selected_id = st.selectbox("Incident ID", incident_ids)
            feedback = st.radio("Was the incident resolved?", ["Resolved", "Partially resolved", "Not resolved"], horizontal=True)
            comments = st.text_area("Comments (optional)", placeholder="What happened after applying the suggested fix?")
            if st.button("Save Feedback"):
                result, error = api_post(f"/incidents/{selected_id}/feedback", {
                    "feedback": feedback,
                    "comments": comments.strip() or None
                })
                if error:
                    st.error(f"Could not save feedback: {error}")
                else:
                    st.success("Feedback saved successfully.")
                    st.rerun()
