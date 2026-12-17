import altair as alt
import pandas as pd
import streamlit as st

import data

db = data.get_db()

data.page_header(
    "Monitoring",
    "The eight control metrics from the project plan, computed live from the internship records. Each has a target "
    "and the point at which the placement cell must act.")

scope = st.segmented_control("Scope", ["All departments"] + data.DEPARTMENTS, default="All departments")
dept = None if scope in (None, "All departments") else scope
m = data.metrics(db, dept)


def status(ok: bool, warn: bool = False) -> str:
    return "On track" if ok else ("Watch" if warn else "Act now")


cards = [
    ("M1 Completion rate", f"{m['completion_rate']}%", "≥ 95% at term end",
     "Completed ÷ registered internships. Mid-cycle this is low by design: most internships are still running.",
     None),
    ("M2 Evaluation pending", f"{m['pending_rate']}%", "≤ 10%; act above 20%",
     "Checkpoints due but not evaluated ÷ checkpoints due.",
     status(m["pending_rate"] <= 10, m["pending_rate"] <= 20)),
    ("M3 Overdue evaluations", f"{m['overdue']}", "0",
     "Checkpoints pending more than 7 days after the due date.", status(m["overdue"] == 0, m["overdue"] < 10)),
    ("M5 Document backlog", f"{m['doc_backlog_rate']}%", "≤ 5%; act above 10%",
     f"{m['doc_backlog']} documents submitted and awaiting verification.",
     status(m["doc_backlog_rate"] <= 5, m["doc_backlog_rate"] <= 10)),
    ("M6 Additional review rate", f"{m['review_rate']}%", "≈ 10% planned; re-plan above 15%",
     f"{m['reviews']} additional review checkpoints so far.",
     status(m["review_rate"] <= 12, m["review_rate"] <= 15)),
    ("M7 Mark corrections", f"{m['corrections']}", "< 2% of evaluations",
     f"Approved corrections this session, out of {m['evaluated']} evaluations.",
     status(m["corrections"] <= 0.02 * max(1, m["evaluated"]))),
]
COLORS = {"On track": data.GREEN, "Watch": data.AMBER, "Act now": data.RED}
cols = st.columns(3)
for i, (title, value, target, helptext, state) in enumerate(cards):
    with cols[i % 3].container(border=True):
        st.metric(title, value, help=helptext)
        tag = data.pill(state, COLORS[state]) + " &nbsp;" if state else ""
        st.markdown(f'{tag}<span class="sites-note">Target {target}</span>', unsafe_allow_html=True)
st.caption("M4 (mentor feedback turnaround) and M8 (duplicate companies blocked) need timestamps that the sample "
           "data does not carry; they are tracked in production from the audit log.")

st.subheader("By department")
rows = []
for d in data.DEPARTMENTS:
    x = data.metrics(db, d)
    rows.append({"Dept": d, "Active": x["active"], "Completed": x["completed"], "Waiting on documents": x["registered"],
                 "Completion %": x["completion_rate"], "Pending %": x["pending_rate"], "Overdue": x["overdue"],
                 "Additional reviews": x["reviews"], "Mean mark": x["mean_mark"]})
tab = pd.DataFrame(rows)
st.dataframe(tab, hide_index=True, column_config={
    "Pending %": st.column_config.ProgressColumn("Pending %", format="%.1f%%", min_value=0, max_value=40),
    "Completion %": st.column_config.ProgressColumn("Completion %", format="%.1f%%", min_value=0, max_value=100)})

st.subheader("Checkpoint marks")
st.caption("Distribution of every mark entered so far. Marks under 40 trigger an additional review.")
cp = data.checkpoints_df(db)
marks = cp[cp["Status"] == "EVALUATED"][["Mark", "Kind", "Dept"]]
if dept:
    marks = marks[marks["Dept"] == dept]
marks = marks.assign(Band=pd.cut(marks["Mark"], [-1, 39.99, 100], labels=["Below 40", "40 and above"]))
hist = alt.Chart(marks).mark_bar().encode(
    x=alt.X("Mark:Q", bin=alt.Bin(step=5), title="Mark (out of 100)"),
    y=alt.Y("count():Q", title="Checkpoints"),
    color=alt.Color("Band:N", scale=alt.Scale(domain=["Below 40", "40 and above"], range=[data.RED, data.BLUE]),
                    legend=alt.Legend(orient="top", title=None)),
    tooltip=[alt.Tooltip("count():Q", title="Checkpoints")]).properties(height=260)
st.altair_chart(hist, use_container_width=True)
