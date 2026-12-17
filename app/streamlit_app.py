"""SITES: Student Internship Tracking and Evaluation System (Case Study 155).

Run from this folder:  streamlit run streamlit_app.py
"""
import streamlit as st

import data

st.set_page_config(page_title="SITES · Internship Tracking", page_icon=":material/school:", layout="wide")
data.style()
db = data.get_db()

pages = {
    "": [
        st.Page("views/overview.py", title="Overview", icon=":material/dashboard:", default=True),
    ],
    "Workflows": [
        st.Page("views/register.py", title="Register internship", icon=":material/how_to_reg:"),
        st.Page("views/documents.py", title="Document verification", icon=":material/fact_check:"),
        st.Page("views/evaluations.py", title="Evaluations", icon=":material/grading:"),
        st.Page("views/companies.py", title="Companies", icon=":material/apartment:"),
    ],
    "Management": [
        st.Page("views/monitoring.py", title="Monitoring", icon=":material/monitoring:"),
        st.Page("views/planning.py", title="Capacity & schedule", icon=":material/timeline:"),
        st.Page("views/risks.py", title="Risk register", icon=":material/warning:"),
    ],
    "Project": [
        st.Page("views/about.py", title="About", icon=":material/info:"),
    ],
}
nav = st.navigation(pages)

with st.sidebar:
    st.markdown("**SITES** · Case Study 155")
    st.divider()
    m = data.metrics(db)
    st.caption(f"Sample data: {m['internships']} internships across 8 departments, generated for demonstration.\n\n"
               f"Reference date: {db['today']:%d %b %Y}\n\n"
               "Every action runs through `prototype/ims_core.py`, the rule engine covered by 30 automated tests.")
    if st.button("Reset sample data", icon=":material/restart_alt:", use_container_width=True):
        data.reset_db()
        st.rerun()

nav.run()
