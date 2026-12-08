import os
import httpx
import streamlit as st

from urllib.parse import quote


API_URL = os.getenv(
    "OPSPILOT_API_URL",
    "http://localhost:8001"
).rstrip("/")


st.set_page_config(
    page_title="OpsPilot AI",
    page_icon="??",
    layout="wide",
)

st.title("?? OpsPilot AI")
st.caption("AI-powered DevOps Incident Investigation Platform")


def api_get(endpoint):
    response = httpx.get(
        f"{API_URL}{endpoint}",
        timeout=15,
    )
    response.raise_for_status()
    return response.json()


def api_post(endpoint, payload):
    response = httpx.post(
        f"{API_URL}{endpoint}",
        json=payload,
        timeout=15,
    )
    response.raise_for_status()
    return response.json()


# ==========================================
# API CONNECTION
# ==========================================

try:
    stats = api_get("/api/stats")
    incident_data = api_get("/api/incidents")

except httpx.HTTPError as exc:
    st.error(f"Cannot connect to OpsPilot API: {exc}")
    st.info("Make sure Docker Compose is running.")
    st.stop()


# ==========================================
# DASHBOARD METRICS
# ==========================================

st.subheader("Incident Overview")

col1, col2, col3, col4, col5 = st.columns(5)

col1.metric("Total Incidents", stats.get("total", 0))
col2.metric("Firing", stats.get("firing", 0))
col3.metric("Resolved", stats.get("resolved", 0))
col4.metric("AI Investigated", stats.get("completed", 0))
col5.metric("Failed", stats.get("failed", 0))

st.divider()


# ==========================================
# INCIDENT HISTORY
# ==========================================

incidents = incident_data.get("incidents", [])

st.subheader("Incident History")

if not incidents:
    st.info("No incidents have been recorded yet.")
    st.stop()

table_data = []

for incident in incidents:
    report = incident.get("report") or {}

    table_data.append({
        "Alert": incident.get("alertname"),
        "Service": incident.get("service"),
        "Severity": incident.get("severity"),
        "Status": incident.get("status"),
        "Investigation": incident.get("investigation_status"),
        "Confidence": report.get("confidence"),
        "Feedback": incident.get("feedback") or "Not reviewed",
    })

st.dataframe(
    table_data,
    use_container_width=True,
    hide_index=True,
)

st.divider()


# ==========================================
# INCIDENT DETAIL
# ==========================================

st.subheader("AI Investigation Details")

def incident_label(item):
    return (
        f"{item.get('alertname')} | "
        f"{item.get('service')} | "
        f"{item.get('incident_key', '')[:16]}"
    )


selected = st.selectbox(
    "Select an incident",
    incidents,
    format_func=incident_label,
)

if selected:

    key = selected["incident_key"]
    encoded_key = quote(key, safe="")

    try:
        detail = api_get(
            f"/api/incidents/{encoded_key}"
        )

        report = detail.get("report") or {}

        st.markdown(f"**Incident:** `{key}`")
        st.write(
            f"Status: {detail.get('status')} | "
            f"Investigation: {detail.get('investigation_status')}"
        )

        if report:

            st.markdown("### Root Cause Analysis")

            st.write(report.get("cause", "Not available"))

            st.metric(
                "AI Confidence",
                f"{report.get('confidence', 0):.0%}",
            )

            st.markdown("### Supporting Evidence")

            for evidence in report.get("evidence", []):
                st.markdown(f"- {evidence}")

            st.markdown("### Suggested Actions")

            for action in report.get("suggested_actions", []):
                st.markdown(f"- {action}")

        else:
            st.info("Investigation report is not available yet.")

        st.divider()

        # ==========================================
        # HUMAN FEEDBACK
        # ==========================================

        st.markdown("### Human Review")

        st.write(
            f"Existing feedback: {detail.get('feedback') or 'Not submitted'}"
        )

        with st.form("incident_feedback"):

            choice = st.radio(
                "Was this AI investigation helpful?",
                ["?? Helpful", "?? Not helpful"],
                horizontal=True,
            )

            comment = st.text_area(
                "Review comment",
                placeholder="Explain what was correct or incorrect...",
            )

            submitted = st.form_submit_button(
                "Submit Feedback"
            )

            if submitted:

                feedback = (
                    "up" if choice.startswith("??") else "down"
                )

                try:
                    api_post(
                        f"/api/incidents/{encoded_key}/feedback",
                        {
                            "feedback": feedback,
                            "comment": comment,
                        },
                    )

                    st.success("Feedback saved successfully!")
                    st.rerun()

                except httpx.HTTPError as exc:
                    st.error(f"Feedback submission failed: {exc}")

    except httpx.HTTPError as exc:
        st.error(f"Could not load incident details: {exc}")


# ==========================================
# FEEDBACK SUMMARY
# ==========================================

st.divider()

st.subheader("Human Feedback Summary")

feedback = stats.get("feedback", {})

col1, col2 = st.columns(2)

col1.metric(
    "Helpful Reports ??",
    feedback.get("up", 0),
)

col2.metric(
    "Reports Needing Improvement ??",
    feedback.get("down", 0),
)

st.caption(
    "OpsPilot AI | Read-only infrastructure investigation. "
    "Remediation requires human approval."
)
