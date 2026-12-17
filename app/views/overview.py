import altair as alt
import pandas as pd
import streamlit as st

import data
from data import core

db = data.get_db()
m = data.metrics(db)
cap = core.planned_checkpoints()

data.page_header(
    "SITES",
    "Where does every internship stand, and whose evaluation is still pending? The **Student Internship Tracking "
    "and Evaluation System** replaces the placement cell's spreadsheets with one live record. It covers each "
    "student's company, documents, mentor, attendance and checkpoint marks across **8 departments × 60 students**.")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Internships tracked", f"{m['internships']}", border=True,
          help="8 departments × 60 students. Registered, active and completed.")
c2.metric("Planned checkpoints", f"{cap['total']:,}", border=True,
          help="480 students × 2 checkpoints = 960, plus 10% additional reviews (48).")
c3.metric("Completion rate", f"{m['completion_rate']}%", border=True,
          help="M1: completed ÷ registered internships. Target ≥ 95% by term end.")
c4.metric("Evaluation pending rate", f"{m['pending_rate']}%", border=True,
          delta=f"{m['pending_rate'] - 10:+.1f} pts vs 10% target", delta_color="inverse",
          help="M2: checkpoints due but not yet evaluated ÷ checkpoints due.")
st.markdown(f'<p class="sites-note">{m["active"]} active, {m["registered"]} waiting on documents, '
            f'{m["completed"]} completed. {m["evaluated"]} of {m["due"]} due checkpoints evaluated; '
            f'{m["overdue"]} overdue by more than 7 days.</p>', unsafe_allow_html=True)

df = data.internships_df(db)
left, right = st.columns([1.05, 1], gap="large")
with left:
    st.subheader("Where every internship stands")
    st.caption("Internship status by department. An internship becomes active once its offer letter and NOC are "
               "verified, and completes when every checkpoint is evaluated.")
    by = df.groupby(["Dept", "Status"]).size().reset_index(name="Internships")
    chart = alt.Chart(by).mark_bar().encode(
        y=alt.Y("Dept:N", sort=data.DEPARTMENTS, title=None, axis=alt.Axis(labelOverlap=False),
                scale=alt.Scale(paddingInner=0.25)),
        x=alt.X("Internships:Q", title="Internships", scale=alt.Scale(domain=[0, 60])),
        color=alt.Color("Status:N", scale=alt.Scale(domain=list(data.STATUS_COLORS),
                                                    range=list(data.STATUS_COLORS.values())),
                        legend=alt.Legend(orient="top", title=None)),
        order=alt.Order("Status:N", sort="descending"),
        tooltip=["Dept", "Status", "Internships"]).properties(height=300)
    st.altair_chart(chart, use_container_width=True)

with right:
    st.subheader("Evaluations pending by department")
    st.caption("Share of due checkpoints still waiting for marks. The dashed line is the 10% target; above 20% "
               "the department is escalated.")
    rows = [{"Dept": d, "Pending %": data.metrics(db, d)["pending_rate"]} for d in data.DEPARTMENTS]
    pdf = pd.DataFrame(rows)
    pdf["Band"] = pd.cut(pdf["Pending %"], [-1, 10, 20, 101], labels=["On target", "Watch", "Escalate"])
    bars = alt.Chart(pdf).mark_bar().encode(
        y=alt.Y("Dept:N", sort=data.DEPARTMENTS, title=None, axis=alt.Axis(labelOverlap=False),
                scale=alt.Scale(paddingInner=0.25)),
        x=alt.X("Pending %:Q", title="Pending %", scale=alt.Scale(domain=[0, max(30, pdf["Pending %"].max() + 5)])),
        color=alt.Color("Band:N", scale=alt.Scale(domain=["On target", "Watch", "Escalate"],
                                                  range=[data.GREEN, data.AMBER, data.RED]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=["Dept", "Pending %", "Band"])
    labels = bars.mark_text(align="left", dx=4, fontSize=11).encode(text=alt.Text("Pending %:Q", format=".1f"))
    rule = alt.Chart(pd.DataFrame({"x": [10]})).mark_rule(strokeDash=[4, 3], color=data.RULE).encode(x="x:Q")
    st.altair_chart((bars + labels + rule).properties(height=300), use_container_width=True)

st.subheader("Needs attention")
a, b = st.columns(2, gap="large")
cp = data.checkpoints_df(db)
with a:
    st.markdown(f"**Overdue evaluations** · {int(cp['Overdue'].sum())} checkpoints pending more than 7 days")
    late = cp[cp["Overdue"]].sort_values("Days late", ascending=False)
    st.dataframe(late[["Student", "Checkpoint", "Mentor", "Days late"]].head(8), hide_index=True,
                 column_config={"Days late": st.column_config.ProgressColumn(
                     "Days late", format="%d", min_value=0, max_value=int(late["Days late"].max() or 1))})
with b:
    pend = df[(df["Offer letter"] == "SUBMITTED") | (df["NOC"] == "SUBMITTED") | (df["Certificate"] == "SUBMITTED")]
    st.markdown(f"**Documents awaiting verification** · {m['doc_backlog']} documents from {len(pend)} students")
    st.dataframe(pend[["Student", "Dept", "Offer letter", "NOC", "Certificate"]].head(8), hide_index=True)
st.page_link("views/monitoring.py", label="All monitoring metrics", icon=":material/arrow_forward:")
