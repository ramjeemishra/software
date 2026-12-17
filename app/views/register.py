from datetime import timedelta

import streamlit as st

import data
from data import core

db = data.get_db()
today = db["today"]
NEW = "+ Add a new company…"

data.page_header(
    "Register internship",
    "A student records where and when the internship runs. SITES checks the duration rule and the duplicate-company "
    "rule before anything is saved, then issues the document checklist.")

companies = {f"{c['name']} · {c['city']}": c for c in db["companies"]}
with st.container(border=True):
    c1, c2, c3 = st.columns([1.3, 1, 1])
    student = c1.text_input("Student name", placeholder="e.g. Ananya Rao")
    dept = c2.selectbox("Department", data.DEPARTMENTS, format_func=lambda d: f"{d} · {data.DEPT_NAMES[d]}")
    role = c3.text_input("Internship role", value="Software intern")

    c1, c2, c3 = st.columns([1.3, 1, 1])
    choice = c1.selectbox("Company", [NEW] + sorted(companies), index=1,
                          help="Choose an existing company, or add a new one. New companies go through the "
                               "duplicate check (BR-05).")
    start = c2.date_input("Start date", value=today + timedelta(days=7), format="DD/MM/YYYY")
    end = c3.date_input("End date", value=today + timedelta(days=63), format="DD/MM/YYYY",
                        help="Duration must be 28–168 days (BR-01).")

    new_co = {}
    if choice == NEW:
        n1, n2, n3 = st.columns([1.3, 1, 1])
        new_co["name"] = n1.text_input("Company name", placeholder="e.g. Nimbus Data Labs Pvt. Ltd.")
        new_co["city"] = n2.text_input("City", placeholder="e.g. Mumbai")
        new_co["gstin"] = n3.text_input("GSTIN (optional)", max_chars=15)

    days = (end - start).days
    st.caption(f"Duration: **{days} days** · allowed {core.MIN_DURATION_DAYS}–{core.MAX_DURATION_DAYS}")
    go = st.button("Register internship", type="primary", icon=":material/arrow_forward:")

if not go:
    st.info("Fill in the details and press **Register internship**. Try an end date less than 4 weeks after the "
            "start, or add \"NIMBUS DATA LABS PRIVATE LIMITED\" in Mumbai as a new company, to see the rules "
            "reject the entry.", icon=":material/info:")
    st.stop()

errors = []
if not student.strip():
    errors.append("Enter the student's name.")
try:
    core.validate_duration(start, end)
except core.ValidationError as e:
    errors.append(f"Duration rule (BR-01): {e}.")

comp = None
if choice == NEW:
    if not new_co["name"].strip() or not new_co["city"].strip():
        errors.append("Enter the new company's name and city.")
    else:
        dup = core.find_duplicate(new_co, db["companies"])
        if dup:
            errors.append(f"Duplicate company (BR-05): this matches existing record **{dup['name']}, {dup['city']}** "
                          f"({dup['company_id']}). Select it from the list instead.")
else:
    comp = companies[choice]

if errors:
    for e in errors:
        st.error(e, icon=":material/block:")
    st.stop()

if comp is None:
    comp = {"company_id": f"C{len(db['companies']) + 1:03d}", "name": new_co["name"].strip(),
            "city": new_co["city"].strip(), "gstin": new_co["gstin"].strip().upper()}
    db["companies"].append(comp)
    data.audit(db, "Student", "Company created", f"{comp['company_id']} {comp['name']}")

prefix = dept.replace("&", "")
n = 1 + sum(1 for k in db["internships"] if k.startswith(prefix))
sid = f"{prefix}{n:03d}"
it = core.Internship(sid, comp["company_id"], start, end)
mentors = db["mentors"][dept]
load = {mm["mentor_id"]: sum(1 for r in db["internships"].values() if r["mentor"] == mm["mentor_id"]) for mm in mentors}
mentor = min(load, key=load.get)
db["internships"][sid] = {"id": sid, "obj": it, "student": student.strip(), "dept": dept, "mentor": mentor,
                          "role": role.strip() or "Intern"}
data.audit(db, "Student", "Internship registered", f"{sid} at {comp['name']}")

st.success(f"Registered **{sid}** for {student.strip()} at **{comp['name']}**, {days} days. Status: REGISTERED. "
           f"Proposed mentor: {data.mentor_name(db, mentor)} (lowest current load, {load[mentor]} mentees).",
           icon=":material/check_circle:")
with st.container(border=True):
    st.markdown("**Document checklist**")
    for d, doc in it.documents.items():
        need = "needed before approval" if d in core.MANDATORY_DOCS else "needed at completion"
        st.markdown(f"{data.doc_pill(doc.status)} &nbsp; {data.DOC_LABELS[d]} · {need}", unsafe_allow_html=True)
st.page_link("views/documents.py", label="Upload and verify documents", icon=":material/arrow_forward:")
