import streamlit as st

import data
from data import core

db = data.get_db()
today = db["today"]

data.page_header(
    "Evaluations",
    "Each active internship has two checkpoints, mid-term and final. Only the assigned mentor can enter a mark; "
    "it must be 0–100 and is locked once submitted. A mark below 40, or attendance below 75%, schedules one "
    "additional review.")

c1, c2 = st.columns(2)
dept = c1.selectbox("Department", data.DEPARTMENTS, format_func=lambda d: f"{d} · {data.DEPT_NAMES[d]}")
mentors = db["mentors"][dept]
mid = c2.selectbox("Signed in as mentor", [m["mentor_id"] for m in mentors],
                   format_func=lambda x: f"{data.mentor_name(db, x)} ({x})")

cp = data.checkpoints_df(db)
mine = cp[cp["Mentor ID"] == mid]
due_pending = mine[(mine["Status"] == "PENDING") & (mine["Due yet"])]
k1, k2, k3, k4 = st.columns(4)
k1.metric("Mentees", sum(1 for r in db["internships"].values() if r["mentor"] == mid), border=True)
k2.metric("Due and pending", len(due_pending), border=True)
k3.metric("Overdue", int(mine["Overdue"].sum()), border=True, help="Pending more than 7 days after the due date (BR-07).")
k4.metric("Evaluated", int((mine["Status"] == "EVALUATED").sum()), border=True)

st.subheader("Pending checkpoints")
pending = mine[mine["Status"] == "PENDING"].sort_values("Due")
if pending.empty:
    st.success("Nothing pending for this mentor.", icon=":material/check_circle:")
else:
    view = pending.assign(State=pending.apply(
        lambda r: f"Overdue {r['Days late']} d" if r["Overdue"] else ("Due" if r["Due yet"] else "Upcoming"), axis=1))
    st.dataframe(view[["Internship", "Student", "Checkpoint", "Due", "State"]], hide_index=True,
                 column_config={"Due": st.column_config.DateColumn(format="DD MMM YYYY")})

    with st.container(border=True):
        st.markdown("**Enter marks**")
        keys = list(pending.index)
        f1, f2, f3 = st.columns([2.2, 1, 2])
        pick = f1.selectbox("Checkpoint", keys, format_func=lambda i: f"{pending.loc[i, 'Student']} · "
                            f"{pending.loc[i, 'Checkpoint']} · due {pending.loc[i, 'Due']:%d %b}")
        raw = f2.text_input("Mark (0–100)", placeholder="e.g. 72.5",
                            help="Typed as text so you can try invalid input such as 105 or 'abc'.")
        remarks = f3.text_input("Remarks", placeholder="Optional")
        if st.button("Submit mark", type="primary", icon=":material/send:"):
            c = pending.loc[pick, "_obj"]
            it = pending.loc[pick, "_it"]
            try:
                value = c.submit_mark(raw.strip(), mid)
                data.audit(db, data.mentor_name(db, mid), "Mark submitted",
                           f"{pending.loc[pick, 'Internship']} {pending.loc[pick, 'Checkpoint']}: {value}")
                review = data.add_review_if_needed(it, c, today)
                st.session_state.eval_msg = (
                    f"Saved {value:g} for {pending.loc[pick, 'Student']} and locked it."
                    + (" " + " and ".join(
                        ([f"the mark is below {core.REVIEW_MARK_THRESHOLD}"] if value < core.REVIEW_MARK_THRESHOLD else [])
                        + ([f"attendance is {it.attendance_pct}%, below {core.MIN_ATTENDANCE_PCT}%"]
                           if it.attendance_pct < core.MIN_ATTENDANCE_PCT else [])).capitalize()
                       + f", so an additional review is scheduled for {review.due:%d %b %Y}." if review else ""))
                st.rerun()
            except core.ValidationError as e:
                st.error(f"Mark rejected (BR-02): {e}.", icon=":material/block:")

if msg := st.session_state.pop("eval_msg", None):
    (st.warning if "additional review" in msg else st.success)(msg, icon=":material/info:")

with st.expander("Correct a locked mark (Placement Officer)", icon=":material/admin_panel_settings:"):
    st.caption("Locked marks can only change through an approved correction. A reason is mandatory and every "
               "correction is written to the audit log (BR-08).")
    done = mine[mine["Status"] == "EVALUATED"]
    if done.empty:
        st.caption("This mentor has no evaluated checkpoints yet.")
    else:
        g1, g2, g3 = st.columns([2.2, 1, 2])
        j = g1.selectbox("Evaluated checkpoint", list(done.index),
                         format_func=lambda i: f"{done.loc[i, 'Student']} · {done.loc[i, 'Checkpoint']} · "
                                               f"{done.loc[i, 'Mark']:g}")
        new = g2.text_input("Corrected mark", key="corr")
        why = g3.text_input("Reason", key="why", placeholder="e.g. rubric total mis-added")
        if st.button("Approve correction"):
            c = done.loc[j, "_obj"]
            old = c.mark
            try:
                v = c.correct_mark(new.strip(), "PLACEMENT_OFFICER", why)
                data.audit(db, "Placement Officer", "Mark corrected",
                           f"{done.loc[j, 'Internship']} {done.loc[j, 'Checkpoint']}: {old:g} → {v:g} ({why.strip()})")
                st.success(f"Corrected {old:g} → {v:g}. Logged.", icon=":material/check_circle:")
            except core.ValidationError as e:
                st.error(f"Correction rejected: {e}.", icon=":material/block:")

st.subheader("Audit log")
if db["audit"]:
    st.dataframe(db["audit"][:50], hide_index=True)
else:
    st.caption("No changes in this session yet. Marks, corrections and document decisions appear here.")
