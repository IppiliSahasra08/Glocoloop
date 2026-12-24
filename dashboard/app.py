
import requests
import streamlit as st
import pandas as pd

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="GlucoLoop | Glucose Intelligence",
    page_icon="🩺",
    layout="wide"
)

# --------------------------------------------------
# STYLING
# --------------------------------------------------

st.markdown("""
<style>
    .main {
        background-color: #f7f9fc;
    }
    .block-container {
        padding-top: 2rem;
    }
    div[data-testid="stMetric"] {
        background: white;
        padding: 16px;
        border-radius: 12px;
        border: 1px solid #e5eaf0;
    }
    .section-label {
        color: #64748b;
        font-size: 0.85rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
    }
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# API HELPERS
# --------------------------------------------------

def get_patient_metrics(patient_id):
    response = requests.get(
        f"{API_URL}/patients/{patient_id}/metrics",
        timeout=15
    )
    response.raise_for_status()
    return response.json()["metrics"]


def ask_glucoloop(patient_id, question):
    response = requests.post(
        f"{API_URL}/ask",
        json={
            "patient_id": patient_id,
            "question": question
        },
        timeout=180
    )
    response.raise_for_status()
    return response.json()


def format_value(value, suffix="", decimals=2):
    if value is None:
        return "N/A"

    try:
        return f"{float(value):.{decimals}f}{suffix}"
    except (ValueError, TypeError):
        return str(value)


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:
    st.title("🩺 GlucoLoop")
    st.caption("Verifiable AI for glucose monitoring")

    st.divider()

    patient_id = st.selectbox(
        "Select synthetic patient",
        [f"P{i:03d}" for i in range(1, 31)],
        index=13
    )

    st.divider()

    st.markdown("**System status**")

    try:
        health = requests.get(
            f"{API_URL}/health",
            timeout=5
        )
        if health.ok:
            st.success("API Connected")
        else:
            st.error("API Unavailable")
    except requests.RequestException:
        st.error("API Disconnected")

    st.caption("Synthetic patient data only")
    st.caption("Not intended for clinical decisions")


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("Glucose Intelligence Dashboard")
st.markdown(
    f"Patient overview and AI-generated insights for **{patient_id}**."
)

st.divider()

# --------------------------------------------------
# PATIENT METRICS
# --------------------------------------------------

st.markdown('<p class="section-label">Patient overview</p>',
            unsafe_allow_html=True)

try:
    metrics = get_patient_metrics(patient_id)

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Mean Glucose",
        format_value(metrics.get("mean_glucose"), " mg/dL")
    )

    col2.metric(
        "Time in Range",
        format_value(metrics.get("time_in_range_pct"), "%")
    )

    col3.metric(
        "Above Range",
        format_value(metrics.get("above_range_pct"), "%")
    )

    col4.metric(
        "Below Range",
        format_value(metrics.get("below_range_pct"), "%")
    )

    with st.expander("View additional glucose statistics"):
        extra_metrics = {
            "Median glucose": format_value(
                metrics.get("median_glucose"), " mg/dL"
            ),
            "Standard deviation": format_value(
                metrics.get("std_deviation"), " mg/dL"
            ),
            "Minimum glucose": format_value(
                metrics.get("minimum"), " mg/dL"
            ),
            "Maximum glucose": format_value(
                metrics.get("maximum"), " mg/dL"
            ),
            "Total readings": metrics.get("total_readings", "N/A")
        }

        st.dataframe(
            pd.DataFrame(
                extra_metrics.items(),
                columns=["Metric", "Value"]
            ),
            hide_index=True,
            use_container_width=True
        )

except requests.RequestException as error:
    st.error(f"Could not retrieve patient metrics: {error}")
    metrics = None

st.divider()

# --------------------------------------------------
# AI INSIGHT ASSISTANT
# --------------------------------------------------

st.markdown('<p class="section-label">AI insight assistant</p>',
            unsafe_allow_html=True)

st.subheader("Ask GlucoLoop")

st.write(
    "Ask a question about the patient's glucose readings. "
    "GlucoLoop will generate an insight and independently verify "
    "its numerical claims."
)

with st.form("question_form"):
    question = st.text_area(
        "Your question",
        placeholder=(
            "Example: What does the patient's time in range mean?"
        ),
        height=90
    )

    submitted = st.form_submit_button(
        "Generate verified insight",
        type="primary",
        use_container_width=True
    )

if submitted:
    if not question.strip():
        st.warning("Please enter a question.")
    else:
        try:
            with st.spinner(
                "Analyzing patient data and verifying claims..."
            ):
                result = ask_glucoloop(patient_id, question)

            st.session_state["last_result"] = result

        except requests.RequestException as error:
            st.error(f"Could not process the question: {error}")


# --------------------------------------------------
# DISPLAY LATEST INSIGHT
# --------------------------------------------------

result = st.session_state.get("last_result")

if result and result.get("patient_id") == patient_id:

    st.divider()
    st.subheader("Generated insight")

    insight = result.get("insight", {})

    st.info(insight.get("summary", "No summary available."))

    observations = insight.get("observations", [])

    if observations:
        st.markdown("**Patient observations**")
        for observation in observations:
            st.markdown(f"- {observation}")
    else:
        st.warning("No verified numerical observations are available.")

    if insight.get("educational_context"):
        with st.expander("Educational context"):
            st.write(insight["educational_context"])

    # ----------------------------------------------
    # VERIFICATION
    # ----------------------------------------------

    st.divider()
    st.subheader("Claim verification")

    audit = result.get("claim_audit", {})

    verified_count = audit.get("verified_count", 0)
    rejected_count = audit.get("rejected_count", 0)

    col1, col2, col3 = st.columns(3)

    col1.metric("Verified claims", verified_count)
    col2.metric("Rejected claims", rejected_count)

    complete = result.get("claims_complete", False)

    col3.metric(
        "Analysis completeness",
        "Complete" if complete else "Incomplete"
    )

    if not complete:
        st.warning(
            "Some required metrics could not be verified: "
            + ", ".join(result.get("missing_metrics", []))
        )

    for item in audit.get("verified_claims", []):
        claim = item.get("claim", {})
        verification = item.get("verification", {})

        with st.expander(
            f"Verified: {claim.get('metric', 'Unknown metric')}"
        ):
            st.write(claim.get("interpretation", ""))

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Claimed value",
                format_value(claim.get("claimed_value"))
            )

            col2.metric(
                "Recomputed value",
                format_value(verification.get("recomputed_value"))
            )

            col3.metric(
                "Absolute difference",
                format_value(verification.get("absolute_difference"))
            )

            st.caption(
                f"Evidence: {verification.get('evidence', {}).get('source', 'N/A')}"
            )

            st.caption(
                f"Readings used: {verification.get('readings_used', 'N/A')}"
            )

            st.caption(verification.get("reason", ""))

    for item in audit.get("rejected_claims", []):
        claim = item.get("claim", {})
        verification = item.get("verification", {})

        with st.expander(
            f"Rejected: {claim.get('metric', 'Unknown metric')}"
        ):
            st.write(claim.get("interpretation", ""))
            st.error(verification.get("reason", "Claim rejected."))

    # ----------------------------------------------
    # SAFETY
    # ----------------------------------------------

    st.divider()
    st.subheader("Safety validation")

    validation = result.get("validation", {})

    if validation.get("safe", False):
        st.success("Response passed safety validation.")
    else:
        st.error("Safety validation detected potential violations.")

    for violation in validation.get("violations", []):
        st.warning(str(violation))

    if insight.get("limitations"):
        with st.expander("Limitations"):
            for limitation in insight["limitations"]:
                st.markdown(f"- {limitation}")

    if insight.get("safety_message"):
        st.warning(insight["safety_message"])

    # ----------------------------------------------
    # RAG SOURCES
    # ----------------------------------------------

    st.divider()
    st.subheader("Educational sources")

    sources = result.get("sources", [])

    if sources:
        for source in sources:
            filename = source.get("filename", "Unknown source")
            url = source.get("url", "")

            st.markdown(f"**{filename}**")

            if url:
                for individual_url in url.split():
                    st.markdown(f"[Open reference]({individual_url})")

            st.caption(
                f"Retrieval distance: {source.get('distance', 'N/A')}"
            )
    else:
        st.caption("No educational sources were retrieved.")

elif result:
    st.caption(
        "The previous insight belongs to another patient. "
        "Submit a new question to generate an insight for this patient."
    )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "GlucoLoop | Synthetic-data research prototype | "
    "For educational purposes only. Not clinically validated."
)
