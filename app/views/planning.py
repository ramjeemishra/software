import os

import altair as alt
import pandas as pd
import streamlit as st

import data
from data import core

db = data.get_db()

data.page_header(
    "Capacity & schedule",
    "The estimation and scheduling answers from the case study, as live calculators. Change an input and the "
    "checkpoint total, the critical path and the project duration recompute.")

tab_cap, tab_sched = st.tabs(["Evaluation capacity", "Schedule & critical path"])

with tab_cap:
    with st.container(border=True):
        a, b, c, d = st.columns(4)
        depts = a.number_input("Departments", 1, 50, 8)
        students = b.number_input("Students per department", 1, 500, 60)
        cps = c.number_input("Checkpoints per student", 1, 6, 2)
        rate = d.slider("Additional review rate", 0, 40, 10, format="%d%%")
    cap = core.planned_checkpoints(depts, students, cps, rate / 100)
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Students", f"{cap['students']:,}", border=True, help=f"{depts} × {students}")
    k2.metric("Regular checkpoints", f"{cap['base']:,}", border=True, help=f"{cap['students']} × {cps}")
    k3.metric("Additional reviews", f"{cap['additional']:,}", border=True,
              help=f"{rate}% × {cap['students']}, rounded up; one extra checkpoint each")
    k4.metric("Total planned checkpoints", f"{cap['total']:,}", border=True, help="Regular + additional")
    st.markdown(f"**Working:** {depts} × {students} × {cps} = {cap['base']:,}; "
                f"{rate}% of {cap['students']:,} students = {cap['additional']:,} reviews; "
                f"total = {cap['base']:,} + {cap['additional']:,} = **{cap['total']:,}**. "
                f"Per department: {cap['total'] / depts:,.1f}.")

    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("**Sensitivity to the review rate**")
        sens = pd.DataFrame([{"Rate": r, "One extra checkpoint": core.planned_checkpoints(depts, students, cps, r / 100)["total"],
                              "Review repeats every checkpoint": cap["base"] + cps * core.planned_checkpoints(depts, students, cps, r / 100)["additional"]}
                             for r in range(0, 41, 5)]).melt("Rate", var_name="Reading", value_name="Total")
        line = alt.Chart(sens).mark_line(point=True).encode(
            x=alt.X("Rate:Q", title="Additional review rate (%)"),
            y=alt.Y("Total:Q", title="Planned checkpoints", scale=alt.Scale(zero=False),
                    axis=alt.Axis(format=",d", minExtent=44)),
            color=alt.Color("Reading:N", scale=alt.Scale(range=[data.BLUE, data.AMBER]),
                            legend=alt.Legend(orient="top", title=None, labelLimit=260, direction="vertical")),
            tooltip=[alt.Tooltip("Rate:Q", title="Rate %"), "Reading", alt.Tooltip("Total:Q", format=",d")])
        rule = alt.Chart(pd.DataFrame({"x": [rate]})).mark_rule(strokeDash=[4, 3], color=data.RULE).encode(x="x:Q")
        st.altair_chart((line + rule).properties(height=260), use_container_width=True)
    with right:
        st.markdown("**Plan against the sample data**")
        m = data.metrics(db)
        st.markdown(f"The sample cohort has produced **{m['reviews']}** additional reviews so far "
                    f"(**{m['review_rate']}%** of students), against the planned 10% (48). Many final checkpoints "
                    "are not yet due, so this rate will still rise.")
        st.progress(min(1.0, m["reviews"] / 48), text=f"{m['reviews']} of 48 planned reviews used")
        st.markdown(f"Workload at 4 mentors per department: **{cap['total'] / (depts * 4):.1f}** checkpoints per "
                    f"mentor per cycle, about **{cap['total'] / (depts * 4) * 0.5:.0f} hours** at 30 minutes each.")

with tab_sched:
    st.caption("Edit a duration to see how the critical path responds. Dependencies are fixed by the case study.")
    base = pd.DataFrame([{"ID": chr(65 + i), "Activity": t, "Days": d, "After": ", ".join(p) or "–"}
                         for i, (t, (d, p)) in enumerate(core.PROJECT_TASKS.items())])
    edited = st.data_editor(base, hide_index=True, disabled=["ID", "Activity", "After"], use_container_width=True,
                            column_config={"Days": st.column_config.NumberColumn(min_value=1, max_value=60, step=1)})
    tasks = {r.Activity: (int(r.Days), core.PROJECT_TASKS[r.Activity][1]) for r in edited.itertuples()}
    cpm = core.critical_path(tasks)
    s1, s2, s3 = st.columns(3)
    s1.metric("Project duration", f"{cpm['duration']} days", border=True,
              delta=f"{cpm['duration'] - 30:+d} vs baseline" if cpm["duration"] != 30 else None, delta_color="inverse")
    s2.metric("Critical path", "–".join(chr(65 + list(tasks).index(t)) for t in cpm["critical"]), border=True)
    par = {"B": "Student Module", "C": "Company Module"}
    slack_task = next(((k, t) for k, t in par.items() if cpm["slack"][t] > 0), None)
    if slack_task:
        sl = cpm["slack"][slack_task[1]]
        s3.metric("Slack on parallel branch", f"{slack_task[0]} · {sl} day{'s' if sl != 1 else ''}", border=True,
                  help="Student (B) and Company (C) modules run in parallel; the shorter one has slack.")
    else:
        s3.metric("Slack on parallel branch", "None", border=True,
                  help="B and C take the same time, so both are critical.")

    g = pd.DataFrame([{"Activity": f"{chr(65 + i)}  {t}", "Start": cpm["es"][t], "Finish": cpm["ef"][t],
                       "Slack end": cpm["lf"][t], "Critical": "Critical" if cpm["slack"][t] == 0 else "Has slack",
                       "Days": tasks[t][0], "Slack": cpm["slack"][t]} for i, t in enumerate(tasks)])
    order = list(g["Activity"])
    bars = alt.Chart(g).mark_bar(height=22).encode(
        y=alt.Y("Activity:N", sort=order, title=None, axis=alt.Axis(labelLimit=220, minExtent=150)),
        x=alt.X("Start:Q", title="Working day"), x2="Finish:Q",
        color=alt.Color("Critical:N", scale=alt.Scale(domain=["Critical", "Has slack"], range=[data.RED, data.BLUE]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=["Activity", "Start", "Finish", "Days", "Slack"])
    slack = alt.Chart(g[g["Slack"] > 0]).mark_bar(height=22, opacity=0.25, color=data.BLUE).encode(
        y=alt.Y("Activity:N", sort=order), x="Finish:Q", x2="Slack end:Q")
    text = alt.Chart(g).mark_text(align="left", dx=4, fontSize=11).encode(
        y=alt.Y("Activity:N", sort=order), x="Finish:Q", text=alt.Text("Days:Q", format="d"))
    st.altair_chart((bars + slack + text).properties(height=260), use_container_width=True)

    table = pd.DataFrame([{"Activity": t, "Dur.": tasks[t][0], "ES": cpm["es"][t], "EF": cpm["ef"][t],
                           "LS": cpm["ls"][t], "LF": cpm["lf"][t], "Slack": cpm["slack"][t],
                           "Critical": cpm["slack"][t] == 0} for t in tasks])
    st.dataframe(table, hide_index=True, use_container_width=True)
    with st.expander("Network diagram (baseline, from the report)"):
        st.image(os.path.join(data.DIAGRAMS, "pm_network.png"))
