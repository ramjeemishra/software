import streamlit as st

import data
from data import core

db = data.get_db()
recs = db["internships"]

data.page_header(
    "Document verification",
    "Documents move PENDING → SUBMITTED → VERIFIED, or back through REJECTED for resubmission. Only the student "
    "submits and only a Placement Officer verifies; an internship goes active only once its offer letter and NOC "
    "are verified.")

ROLE_CODES = {"Student": "STUDENT", "Placement Officer": "PLACEMENT_OFFICER"}
role = st.segmented_control("Acting as", list(ROLE_CODES), default="Placement Officer",
                            help="Switch roles to see the access rules in action: a student cannot verify a "
                                 "document, an officer cannot submit one.")
role = role or "Placement Officer"

queue = [r for r in recs.values() if any(d.status == "SUBMITTED" for d in r["obj"].documents.values())]
queue_ids = {r["id"] for r in queue}
m = data.metrics(db)
c1, c2, c3 = st.columns(3)
c1.metric("Awaiting verification", m["doc_backlog"], border=True, help="Documents in SUBMITTED status.")
c2.metric("Students in queue", len(queue), border=True)
c3.metric("Waiting on documents", m["registered"], border=True,
          help="Internships still REGISTERED because the offer letter or NOC is not verified.")


def label(r):
    it = r["obj"]
    flag = " · in queue" if r["id"] in queue_ids else ""
    return f"{r['id']} · {r['student']} · {it.status.title()}{flag}"


options = [r["id"] for r in queue] + [k for k in recs if k not in queue_ids]
sel = st.selectbox("Internship", options, format_func=lambda k: label(recs[k]),
                   help="Students with documents awaiting verification are listed first.")
r = recs[sel]
it = r["obj"]
comp = data.company(db, it.company_id)

with st.container(border=True):
    st.markdown(f"**{r['student']}** · {r['dept']} · {comp['name']}, {comp['city']} · "
                f"{it.start:%d %b} – {it.end:%d %b %Y} &nbsp; "
                f"{data.pill(it.status, data.STATUS_COLORS[it.status])}", unsafe_allow_html=True)
    for code, doc in it.documents.items():
        c1, c2, c3 = st.columns([1.4, 1, 2.6], vertical_alignment="center")
        c1.markdown(f"**{data.DOC_LABELS[code]}**")
        c2.markdown(data.doc_pill(doc.status), unsafe_allow_html=True)
        with c3:
            nxt = sorted(core.DOC_TRANSITIONS[doc.status])
            if not nxt:
                st.caption("Final state")
                continue
            cols = st.columns(len(nxt) + (1 if "REJECTED" in nxt else 0))
            reason = ""
            if "REJECTED" in nxt:
                reason = cols[-1].text_input("Reason", key=f"why-{sel}-{code}", label_visibility="collapsed",
                                             placeholder="Reason")
            for i, to in enumerate(nxt):
                verb = {"SUBMITTED": "Submit" if doc.status == "PENDING" else "Resubmit",
                        "VERIFIED": "Verify", "REJECTED": "Reject"}[to]
                if cols[i].button(verb, key=f"{sel}-{code}-{to}", use_container_width=True):
                    if to == "REJECTED" and not reason.strip():
                        st.toast("A rejection needs a reason.", icon=":material/error:")
                        continue
                    try:
                        doc.transition(to, ROLE_CODES[role])
                        data.audit(db, role, f"Document {to.lower()}", f"{sel} {data.DOC_LABELS[code]}"
                                   + (f": {reason.strip()}" if reason.strip() else ""))
                        st.rerun()
                    except core.ValidationError as e:
                        st.toast(f"Blocked: {e}", icon=":material/block:")

    b1, b2, _ = st.columns([1, 1, 2])
    if it.status == "REGISTERED" and b1.button("Approve internship", type="primary", icon=":material/check:"):
        try:
            if role != "Placement Officer":
                raise core.ValidationError("Only a Placement Officer can approve an internship")
            it.approve()
            data.schedule_checkpoints(it, r["mentor"])
            data.audit(db, role, "Internship approved", f"{sel}; checkpoints scheduled")
            st.rerun()
        except core.ValidationError as e:
            st.error(f"Approval blocked: {e}.", icon=":material/block:")
    if it.status == "ACTIVE" and b1.button("Mark completed", type="primary", icon=":material/task_alt:"):
        try:
            if role != "Placement Officer":
                raise core.ValidationError("Only a Placement Officer can close an internship")
            it.complete()
            data.audit(db, role, "Internship completed", sel)
            st.rerun()
        except core.ValidationError as e:
            st.error(f"Completion blocked (BR-06): {e}.", icon=":material/block:")
    if it.checkpoints:
        b2.caption(" · ".join(f"{'Review' if c.kind != 'REGULAR' else f'CP{c.number}'}: "
                              f"{c.mark if c.mark is not None else 'pending'}" for c in it.checkpoints)
                   + f" · attendance {it.attendance_pct}%")

with st.expander("Status history for this internship"):
    hist = [{"Document": data.DOC_LABELS[k], "From": a, "To": b, "By": who.replace("_", " ").title()}
            for k, d in it.documents.items() for a, b, who in d.history]
    if hist:
        st.dataframe(hist, hide_index=True)
    else:
        st.caption("No document has been submitted yet.")

st.subheader("Verification queue")
rows = [{"ID": q["id"], "Student": q["student"], "Dept": q["dept"],
         **{data.DOC_LABELS[k]: d.status for k, d in q["obj"].documents.items()}} for q in queue]
st.dataframe(rows, hide_index=True)
