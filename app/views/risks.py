import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

import data
from data import core

data.page_header(
    "Risk register",
    "Exposure = probability × impact. Missing documents and delayed mentor feedback tie at 3.0; ties are broken by "
    "the higher impact, so missing documents ranks first. Edit P or I to re-rank.")

base = pd.DataFrame(core.PROJECT_RISKS).rename(columns={"id": "ID", "name": "Risk", "p": "P", "i": "I"})
edited = st.data_editor(base, hide_index=True, disabled=["ID", "Risk"], use_container_width=True,
                        column_config={"P": st.column_config.NumberColumn("Probability", min_value=0.0, max_value=1.0,
                                                                          step=0.05, format="%.2f"),
                                       "I": st.column_config.NumberColumn("Impact (1–10)", min_value=1, max_value=10,
                                                                          step=1)})
ranked = core.rank_risks([{"id": r.ID, "name": r.Risk, "p": float(r.P), "i": float(r.I)} for r in edited.itertuples()])
rk = pd.DataFrame(ranked)
rk.insert(0, "Rank", range(1, len(rk) + 1))
rk["Level"] = pd.cut(rk["exposure"], [-1, 1.5, 2.5, 3.5, 100], right=False,
                     labels=["Low", "Medium", "High-medium", "High"])

left, right = st.columns([1.15, 1], gap="large")
with left:
    st.markdown("**Ranking**")
    st.dataframe(rk.rename(columns={"id": "ID", "name": "Risk", "exposure": "Exposure"})[
                     ["Rank", "ID", "Risk", "Exposure", "Level"]],
                 hide_index=True, use_container_width=True,
                 column_config={"Rank": st.column_config.NumberColumn(width="small"),
                                "ID": st.column_config.TextColumn(width="small"),
                                "Risk": st.column_config.TextColumn(width="medium"),
                                "Exposure": st.column_config.ProgressColumn("Exposure", format="%.2f", width="small",
                                                                            min_value=0, max_value=10)})
with right:
    P, I = np.meshgrid(np.linspace(0.01, 1, 40), np.linspace(0.25, 10, 40))
    grid = pd.DataFrame({"P": P.ravel(), "I": I.ravel(), "E": (P * I).ravel()})
    heat = alt.Chart(grid).mark_rect(opacity=0.55).encode(
        x=alt.X("P:Q", bin=alt.Bin(maxbins=40), title="Probability",
              axis=alt.Axis(labelOverlap=True, format=".1f")),
        y=alt.Y("I:Q", bin=alt.Bin(maxbins=40), title="Impact",
              axis=alt.Axis(labelOverlap=True, format="d")),
        color=alt.Color("E:Q", scale=alt.Scale(domain=[0, 1.5, 2.5, 3.5, 10],
                                               range=["#E6F0E2", "#F6EBC8", "#F3D2B8", "#EDB7AE", "#E39C92"]),
                        legend=None))
    pts = alt.Chart(rk).mark_circle(size=170, color=data.INK).encode(
        x="p:Q", y="i:Q", tooltip=["id", "name", "p", "i", "exposure"])
    lab = alt.Chart(rk).mark_text(dx=10, dy=-10, align="left", fontSize=12, fontWeight="bold", color=data.INK).encode(
        x="p:Q", y="i:Q", text=alt.Text("id:N"))
    st.altair_chart((heat + pts + lab).properties(height=320), use_container_width=True)

st.subheader("RMMM plan")
RMMM = {
    "R1": ("Mandatory checklist; internship cannot go active until documents are verified; deadline 7 days before start.",
           "Document backlog (M5); weekly missing-documents report.",
           "Officer follows up; approval held; escalate to HOD after 7 days."),
    "R2": ("0–100 validation; rubric totals computed; confirm screen; marks locked on submit.",
           "Correction rate (M7); outliers beyond 2 SD of the department mean.",
           "Correction workflow with officer approval and audit log; 7-day grievance window."),
    "R3": ("Reminders before and on the due date; mentor load cap; mobile-friendly entry.",
           "Pending rate (M2), overdue count (M3), turnaround (M4), weekly.",
           "Escalate to HOD at 7 days overdue; reassign to a backup mentor at 14 days."),
    "R4": ("Unique GSTIN; normalised name + city check; pick companies from a list.",
           "Duplicates blocked (M8); monthly duplicate scan.",
           "Admin merge tool re-links internships; merge logged."),
}
for row in rk.itertuples():
    mit, mon, man = RMMM[row.id]
    with st.expander(f"#{row.Rank}  {row.id} {row.name} · exposure {row.exposure:.2f}"):
        a, b, c = st.columns(3)
        a.markdown(f"**Mitigation**\n\n{mit}")
        b.markdown(f"**Monitoring**\n\n{mon}")
        c.markdown(f"**Management**\n\n{man}")
