import streamlit as st
import requests
from datetime import datetime

st.set_page_config(
    page_title="Academic Review Console",
    page_icon="🎓",
    layout="wide",
)

N8N_BASE_URL = st.secrets["N8N_BASE_URL"]
N8N_OPEN_CASES_URL = (
    f"{N8N_BASE_URL}/webhook/academic-review/open-cases"
)
N8N_RESPONSE_URL = (
    f"{N8N_BASE_URL}/webhook/academic-review/respond"
)
N8N_RESOLVE_EXTERNAL_URL = (
    f"{N8N_BASE_URL}/webhook/academic-review/resolve-external"
)
N8N_RESOLVED_CASES_URL = (
    f"{N8N_BASE_URL}/webhook/academic-review/resolved-cases"
)
N8N_FEEDBACK_URL = (
    f"{N8N_BASE_URL}/webhook/academic-review/feedback"
)

def get_open_cases():
    response = requests.get(N8N_OPEN_CASES_URL, timeout=10)
    response.raise_for_status()

    if not response.text.strip():
        raise ValueError("n8n returned an empty response.")

    try:
        data = response.json()
    except requests.exceptions.JSONDecodeError:
        raise ValueError(
            f"n8n did not return valid JSON. "
            f"Response received: {response.text[:500]}"
        )

    return data.get("cases", [])


def get_resolved_cases():
    response = requests.get(N8N_RESOLVED_CASES_URL, timeout=10)
    response.raise_for_status()

    if not response.text.strip():
        raise ValueError("n8n returned an empty response.")

    try:
        data = response.json()
    except requests.exceptions.JSONDecodeError:
        raise ValueError(
            f"n8n did not return valid JSON. "
            f"Response received: {response.text[:500]}"
        )

    return data.get("cases", [])


def submit_academic_response(case_id, decision, reviewer_notes):
    payload = {
        "caseId": case_id,
        "decision": decision,
        "reviewerNotes": reviewer_notes,
    }

    response = requests.post(
        N8N_RESPONSE_URL,
        json=payload,
        timeout=10,
    )

    response.raise_for_status()

    if not response.text.strip():
        raise ValueError("n8n returned an empty response.")

    try:
        return response.json()
    except requests.exceptions.JSONDecodeError:
        raise ValueError(
            f"n8n did not return valid JSON. "
            f"Response received: {response.text[:500]}"
        )


def resolve_case_externally(case_id, resolution_notes):
    payload = {
        "caseId": case_id,
        "resolutionNotes": resolution_notes,
    }

    response = requests.post(
        N8N_RESOLVE_EXTERNAL_URL,
        json=payload,
        timeout=10,
    )

    response.raise_for_status()

    if not response.text.strip():
        raise ValueError("n8n returned an empty response.")

    try:
        return response.json()
    except requests.exceptions.JSONDecodeError:
        raise ValueError(
            f"n8n did not return valid JSON. "
            f"Response received: {response.text[:500]}"
        )


def save_case_feedback(case_id, feedback_topic, improvement_flag):
    payload = {
        "caseId": case_id,
        "feedbackTopic": feedback_topic,
        "improvementFlag": improvement_flag,
    }

    response = requests.post(
        N8N_FEEDBACK_URL,
        json=payload,
        timeout=10,
    )

    response.raise_for_status()

    if not response.text.strip():
        raise ValueError("n8n returned an empty response.")

    try:
        return response.json()
    except requests.exceptions.JSONDecodeError:
        raise ValueError(
            f"n8n did not return valid JSON. "
            f"Response received: {response.text[:500]}"
        )


def format_time(timestamp):
    if not timestamp:
        return "Unknown"

    try:
        dt = datetime.fromisoformat(timestamp)
        return dt.strftime("%b %d, %Y at %I:%M %p")
    except ValueError:
        return timestamp


def calculate_hours_between(start, end):
    if not start or not end:
        return None

    try:
        start_dt = datetime.fromisoformat(start)
        end_dt = datetime.fromisoformat(end)

        return (end_dt - start_dt).total_seconds() / 3600
    except ValueError:
        return None


st.title("Academic Review Console")
st.caption("Review and manage student assignment clarification requests.")

st.divider()


def display_requirements(requirements_text):
    if not requirements_text:
        st.info("No requirement details were provided.")
        return

    sections = requirements_text.split("\n\n")

    for section in sections:
        lines = section.strip().split("\n")

        if not lines:
            continue

        requirement = lines[0].removeprefix("• ").strip()

        evidence_lines = lines[1:]
        evidence = " ".join(line.strip() for line in evidence_lines)

        if evidence.startswith("Evidence:"):
            evidence = evidence.removeprefix("Evidence:").strip()

        with st.container(border=True):
            st.markdown(f"**{requirement}**")

            if evidence:
                st.caption("AUTOMATED EVIDENCE")
                st.write(evidence)

            st.warning("Needs Academic Clarification")


def show_case_detail(case):
    if st.button("← Back to Open Cases"):
        st.session_state.pop("selected_case", None)
        st.rerun()

    status = case.get("status")
    
    st.title("Academic Review Case")
    st.caption(case.get("caseId", "No case ID"))

    col1, col2, col3 = st.columns(3)

    with col1:
        st.write("**Assignment**")
        st.write(
            case.get("assignmentName")
            or case.get("fileName", "Unknown")
        )

        st.caption(
            f"Uploaded file: {case.get('fileName', 'Unknown')}"
)

    with col2:
        st.write("**Student Email**")
        st.write(case.get("studentEmail", "Not available"))

    with col3:
        st.write("**Status**")
        status = case.get("status")

        if status == "PENDING_ACADEMIC_REVIEW":
            st.write("🟡 Pending Academic Review")
        elif status == "AWAITING_STUDENT_INFORMATION":
            st.write("🔵 Awaiting Student Information")
        else:
            st.write(status or "Unknown")

    st.caption(
        f"Escalated {format_time(case.get('escalatedAt'))}"
    )

    st.divider()

    st.subheader("Requirements Requiring Clarification")

    display_requirements(
        case.get("requirementsForReview")
    )

    st.divider()

    st.subheader("Student Verification")

    st.write("**Student decision**")
    st.write(
        case.get(
            "studentVerificationDecision",
            "No decision recorded."
        )
    )

    st.write("**Student Question / Verification Notes**")

    verification_notes = case.get("verificationNotes")

    if verification_notes:
        st.info(verification_notes)
    else:
        st.write("No verification notes were provided.")

    original_notes = case.get("studentNotes")

    if original_notes:
        st.write("**Original student notes**")
        st.write(original_notes)

    st.divider()

    if status == "PENDING_ACADEMIC_REVIEW":
        st.subheader("Academic Response")

        decision_labels = {
            "Confirm Published Requirement": "REQUIREMENT_CONFIRMED",
            "Provide Alternate Guidance": "ALTERNATE_GUIDANCE",
            "Request More Information": "MORE_INFORMATION_NEEDED",
        }

        with st.form("academic_response_form"):
            selected_label = st.radio(
                "Academic decision",
                options=list(decision_labels.keys()),
            )

            reviewer_notes = st.text_area(
                "Reviewer guidance",
                placeholder=(
                    "Provide clear guidance for the student. "
                    "This response will become part of the case record."
                ),
                height=150,
            )

            submitted = st.form_submit_button(
                "Submit Response",
                type="primary",
            )

        if submitted:
            if not reviewer_notes.strip():
                st.warning(
                    "Please provide reviewer guidance before submitting."
                )
            else:
                try:
                    result = submit_academic_response(
                        case.get("caseId"),
                        decision_labels[selected_label],
                        reviewer_notes.strip(),
                    )

                    st.success("Academic response submitted successfully.")

                    st.session_state.pop("selected_case", None)

                    st.rerun()

                except (requests.RequestException, ValueError) as error:
                    st.error("Unable to submit the academic response.")
                    st.exception(error)

    elif status == "AWAITING_STUDENT_INFORMATION":
        st.subheader("Academic Response")

        st.info(
            "Additional information has been requested from the student. "
            "This case remains open while awaiting their response."
        )

        st.write("**Decision**")
        st.write("More Information Requested")

        reviewer_guidance = case.get("academicReviewerNotes")

        st.write("**Reviewer Guidance**")

        if reviewer_guidance:
            st.write(reviewer_guidance)
        else:
            st.write("No reviewer guidance was recorded.")

        responded_at = case.get("academicRespondedAt")

        if responded_at:
            st.caption(
                f"Academic response sent "
                f"{format_time(responded_at)}"
            )


    # -----------------------------------------
    # Feedback / improvement opportunity
    # -----------------------------------------

    st.divider()

    with st.expander("💡 Feedback & Improvement"):
        st.caption(
            "Flag this case if it represents a recurring source "
            "of student confusion or an opportunity to improve guidance."
        )

        feedback_topics = {
            "Document / Citation Formatting": "FORMATTING",
            "Source Requirements": "SOURCE_REQUIREMENTS",
            "Word Count / Length": "WORD_COUNT_LENGTH",
            "Assignment Instructions": "ASSIGNMENT_INSTRUCTIONS",
            "Submission Requirements": "SUBMISSION_REQUIREMENTS",
            "Quantitative / Calculation Requirements":
                "QUANTITATIVE_REQUIREMENTS",
            "Other": "OTHER",
        }

        selected_topic = st.selectbox(
            "Feedback topic",
            options=list(feedback_topics.keys()),
        )

        improvement_flag = st.checkbox(
            "Flag as improvement opportunity"
        )

        if st.button(
            "Save Feedback",
            type="secondary",
            key=f"feedback_{case.get('caseId')}",
        ):
            if not improvement_flag:
                st.warning(
                    "Select 'Flag as improvement opportunity' "
                    "before saving feedback."
                )
            else:
                try:
                    save_case_feedback(
                        case.get("caseId"),
                        feedback_topics[selected_topic],
                        improvement_flag,
                    )

                    st.success(
                        "Feedback saved as an improvement opportunity."
                    )

                except (requests.RequestException, ValueError) as error:
                    st.error("Unable to save case feedback.")
                    st.exception(error)

    # -----------------------------------------
    # External / administrative case resolution
    # -----------------------------------------

    st.divider()

    with st.expander("Close Case Without Academic Response"):
        st.caption(
            "Use this when the case was resolved outside the console, "
            "is a duplicate, or otherwise no longer requires academic review."
        )

        external_notes = st.text_area(
            "Resolution reason",
            placeholder=(
                "Example: Duplicate request; original case is already "
                "being handled."
            ),
            key="external_resolution_notes",
        )

        if st.button(
            "Resolve Externally",
            type="secondary",
        ):
            if not external_notes.strip():
                st.warning(
                    "Please provide a reason for closing the case."
                )
            else:
                try:
                    resolve_case_externally(
                        case.get("caseId"),
                        external_notes.strip(),
                    )

                    st.success("Case resolved successfully.")

                    st.session_state.pop("selected_case", None)
                    st.rerun()

                except (requests.RequestException, ValueError) as error:
                    st.error("Unable to resolve the case.")
                    st.exception(error)


page = st.sidebar.radio(
    "Navigation",
    ["Open Cases", "Resolved Cases", "Insights"],
)


if page == "Open Cases" and "selected_case" in st.session_state:
    show_case_detail(st.session_state.selected_case)
    st.stop()


if page == "Open Cases":
    try:
        cases = get_open_cases()

        st.metric("Open Cases", len(cases))

        st.subheader("Pending Academic Review")

        if not cases:
            st.success("No cases are currently awaiting academic review.")

        for case in cases:
            with st.container(border=True):
                col1, col2, col3 = st.columns([2, 2, 1])

                with col1:
                    st.subheader(case.get("assignmentName") or case.get("fileName", "Unknown assignment"))
                    st.caption(case.get("caseId", "No case ID"))

                with col2:
                    st.write("**Student:**")
                    st.write(case.get("studentEmail", "Not available"))

                with col3:
                    st.write("**Status:**")
                    status = case.get("status")

                    if status == "PENDING_ACADEMIC_REVIEW":
                        st.write("🟡 Pending Academic Review")
                    elif status == "AWAITING_STUDENT_INFORMATION":
                        st.write("🔵 Awaiting Student Information")
                    else:
                        st.write(status or "Unknown")

                st.write("**Reason for Review**")
                st.write(case.get("reviewReason", "No review reason provided."))

                st.caption(
                    f"Escalated {format_time(case.get('escalatedAt'))}"
                )

                if st.button(
                    "Review Case",
                    key=f"review_{case.get('caseId')}",
                    type="primary",
                ):
                    st.session_state.selected_case = case
                    st.rerun()


    except (requests.RequestException, ValueError) as error:
        st.error("Unable to retrieve academic review cases.")
        st.exception(error)

elif page == "Resolved Cases":
    try:
        resolved_cases = get_resolved_cases()

        st.metric("Resolved Cases", len(resolved_cases))
        st.subheader("Case History")

        if not resolved_cases:
            st.info("No resolved cases are available.")

        for case in resolved_cases:
            with st.container(border=True):
                col1, col2, col3 = st.columns([2, 2, 1])

                with col1:
                    st.subheader(
                        case.get("assignmentName") or case.get("fileName", "Unknown assignment")
                    )
                    st.caption(case.get("caseId", "No case ID"))

                with col2:
                    st.write("**Student:**")
                    st.write(
                        case.get("studentEmail") or "Not available"
                    )

                with col3:
                    method = case.get("resolutionMethod")

                    if method == "IN_APP":
                        st.write("✅ In App")
                    elif method == "EXTERNAL":
                        st.write("🔵 External")
                    else:
                        st.write("Resolved")

                decision = case.get("academicReviewDecision")

                if decision:
                    readable_decision = {
                        "REQUIREMENT_CONFIRMED":
                            "Published Requirement Confirmed",
                        "ALTERNATE_GUIDANCE":
                            "Alternate Guidance Provided",
                        "MORE_INFORMATION_NEEDED":
                            "More Information Requested",
                    }.get(decision, decision)

                    st.write("**Academic Decision**")
                    st.write(readable_decision)

                notes = case.get("academicReviewerNotes")

                if notes:
                    st.write("**Resolution / Reviewer Notes**")
                    st.write(notes)

                st.caption(
                    f"Resolved "
                    f"{format_time(case.get('resolvedAt'))}"
                )

    except (requests.RequestException, ValueError) as error:
        st.error("Unable to retrieve resolved cases.")
        st.exception(error)

elif page == "Insights":
    try:
        open_cases = get_open_cases()
        resolved_cases = get_resolved_cases()
        all_cases = open_cases + resolved_cases

        total_cases = len(open_cases) + len(resolved_cases)
        pending_review = sum(
            1
            for case in open_cases
            if case.get("status") == "PENDING_ACADEMIC_REVIEW"
        )

        awaiting_student = sum(
            1
            for case in open_cases
            if case.get("status") == "AWAITING_STUDENT_INFORMATION"
        )
        total_resolved = len(resolved_cases)

        # -----------------------------------
        # Resolution time
        # -----------------------------------

        resolution_times = []

        for case in resolved_cases:
            hours = calculate_hours_between(
                case.get("escalatedAt"),
                case.get("resolvedAt"),
            )

            if hours is not None and hours >= 0:
                resolution_times.append(hours)

        average_resolution_time = (
            sum(resolution_times) / len(resolution_times)
            if resolution_times
            else None
        )

        # -----------------------------------
        # Header
        # -----------------------------------

        st.subheader("Academic Review Insights")

        st.caption(
            "Operational metrics from academic clarification cases."
        )

        # -----------------------------------
        # Main metrics
        # -----------------------------------

        col1, col2, col3, col4, col5 = st.columns(5)

        with col1:
            st.metric("Total Cases", total_cases)

        with col2:
            st.metric("Pending Review", pending_review)

        with col3:
            st.metric("Awaiting Student", awaiting_student)

        with col4:
            st.metric("Resolved", total_resolved)

        with col5:
            if average_resolution_time is not None:
                st.metric(
                    "Avg. Resolution Time",
                    f"{average_resolution_time:.1f} hr",
                )
            else:
                st.metric(
                    "Avg. Resolution Time",
                    "N/A",
                )

        st.divider()

        # -----------------------------------
        # Resolution methods
        # -----------------------------------

        st.subheader("Resolution Methods")

        in_app = sum(
            1
            for case in resolved_cases
            if case.get("resolutionMethod") == "IN_APP"
        )

        external = sum(
            1
            for case in resolved_cases
            if case.get("resolutionMethod") == "EXTERNAL"
        )

        col1, col2 = st.columns(2)

        with col1:
            st.metric("Resolved In App", in_app)

        with col2:
            st.metric("Resolved Externally", external)

        st.divider()

        # -----------------------------------
        # Academic decisions
        # -----------------------------------

        st.subheader("Academic Review Outcomes")

        confirmed = sum(
            1
            for case in resolved_cases
            if case.get("academicReviewDecision")
            == "REQUIREMENT_CONFIRMED"
        )

        alternate = sum(
            1
            for case in resolved_cases
            if case.get("academicReviewDecision")
            == "ALTERNATE_GUIDANCE"
        )

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                "Requirement Confirmed",
                confirmed,
            )

        with col2:
            st.metric(
                "Alternate Guidance",
                alternate,
            )

        st.divider()


        # -----------------------------------
        # Improvement opportunities
        # -----------------------------------

        flagged_cases = [
            case for case in all_cases
            if case.get("improvementFlag") is True
        ]

        topic_labels = {
            "FORMATTING": "Formatting",
            "SOURCE_REQUIREMENTS": "Source Requirements",
            "WORD_COUNT_LENGTH": "Word Count / Length",
            "ASSIGNMENT_INSTRUCTIONS": "Assignment Instructions",
            "SUBMISSION_REQUIREMENTS": "Submission Requirements",
            "QUANTITATIVE_REQUIREMENTS":
                "Quantitative / Calculation Requirements",
            "OTHER": "Other",
        }

        topic_counts = {}

        for case in flagged_cases:
            topic = case.get("feedbackTopic")

            if topic:
                topic_counts[topic] = topic_counts.get(topic, 0) + 1

        st.subheader("Recurring Improvement Opportunities")

        st.caption(
            "Topics manually flagged by academic reviewers as recurring "
            "sources of student confusion or opportunities to improve guidance."
        )

        if not topic_counts:
            st.info("No improvement opportunities have been flagged yet.")
        else:
            sorted_topics = sorted(
                topic_counts.items(),
                key=lambda item: item[1],
                reverse=True,
            )

            for topic, count in sorted_topics:
                label = topic_labels.get(topic, topic)

                with st.container(border=True):
                    st.markdown(f"**{label}**")
                    st.write(f"{count} flagged case{'s' if count != 1 else ''}")

        # -----------------------------------
        # Feedback-loop interpretation
        # -----------------------------------

        st.subheader("Feedback Loop")

        st.info(
            "Academic reviewers can manually flag cases that represent "
            "recurring sources of student confusion. These structured feedback "
            "signals are aggregated across cases to help the academic team "
            "identify patterns and prioritize improvements to assignment "
            "guidance, student resources, retrieval logic, and routing rules."
        )

    except (requests.RequestException, ValueError) as error:
        st.error("Unable to retrieve review insights.")
        st.exception(error)