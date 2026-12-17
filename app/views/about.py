import os

import streamlit as st

import data

data.page_header(
    "About",
    "SITES is the frontend for **Case Study 155: Student Internship Tracking and Evaluation System** "
    "(Software Engineering & Project Management, B.Tech CSE, Semester III).")

st.subheader("How it is built")
st.markdown(
    "- **Rules:** `prototype/ims_core.py` implements the business rules BR-01 to BR-08, the capacity formula, the "
    "critical-path method and risk ranking. Every button in this app calls it, and `prototype/test_ims.py` covers "
    "it with 30 automated tests.\n"
    "- **Data:** a seeded sample of 480 fictional students, 30 fictional companies and 32 mentors, generated "
    "relative to today's date. Changes you make last for your browser session; *Reset sample data* restores it.\n"
    "- **Stack:** Python, Streamlit, Altair, pandas.")

st.subheader("Business rules enforced")
st.dataframe([
    {"Rule": "BR-01", "Description": "Duration 28–168 days, end after start", "Where": "Register internship"},
    {"Rule": "BR-02", "Description": "Marks 0–100, assigned mentor only, locked on submit", "Where": "Evaluations"},
    {"Rule": "BR-03", "Description": "Document states and who may move them", "Where": "Document verification"},
    {"Rule": "BR-04", "Description": "Mark < 40 or attendance < 75% → additional review", "Where": "Evaluations"},
    {"Rule": "BR-05", "Description": "Duplicate company by GSTIN or normalised name + city", "Where": "Companies, Register"},
    {"Rule": "BR-06", "Description": "Completion needs all checkpoints, certificate, 75% attendance", "Where": "Document verification"},
    {"Rule": "BR-07", "Description": "Overdue 7 days after the due date", "Where": "Overview, Evaluations, Monitoring"},
    {"Rule": "BR-08", "Description": "Corrections need officer approval and a reason; audited", "Where": "Evaluations"},
], hide_index=True, use_container_width=True)

st.subheader("Project deliverables")
st.markdown("The full report holds the SRS, UML package, project plan, capacity analysis, test plan with evidence, "
            "and the risk register with closure note. The study guide explains the project and the subject in plain language.")
downloads = [("Download the project report", "SITES Project Report.pdf"),
             ("Download the study guide", "SITES Study Guide.pdf")]
cols = st.columns(len(downloads))
for col, (label, name) in zip(cols, downloads):
    path = os.path.join(data.ROOT, name)
    if os.path.exists(path):
        with open(path, "rb") as f:
            col.download_button(label, f, file_name=name, mime="application/pdf", icon=":material/download:")

st.subheader("UML diagrams")
diag = {"Use case": "uml_usecase.png", "Class": "uml_class.png", "Sequence: registration": "uml_sequence_registration.png",
        "Sequence: evaluation": "uml_sequence_evaluation.png", "Activity: registration": "uml_activity_registration.png",
        "Activity: evaluation": "uml_activity_evaluation.png", "Document states": "uml_state_document.png"}
pick = st.segmented_control("Diagram", list(diag), default="Use case")
st.image(os.path.join(data.DIAGRAMS, diag[pick or "Use case"]))

st.caption("Run locally: `pip install -r requirements.txt` then `streamlit run app/streamlit_app.py`.")
