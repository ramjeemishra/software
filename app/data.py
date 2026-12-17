"""Sample data and shared helpers for the SITES Streamlit frontend.

All business rules come from prototype/ims_core.py, the same module the
30 automated tests exercise, so the UI cannot bypass them.
"""
from __future__ import annotations

import os
import random
import sys
from datetime import date, datetime, timedelta

import pandas as pd
import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "prototype"))
import ims_core as core  # noqa: E402

DIAGRAMS = os.path.join(ROOT, "diagrams")
SEED = 155

DEPARTMENTS = ["CSE", "IT", "AI&DS", "ECE", "EEE", "MECH", "CIVIL", "CHEM"]
DEPT_NAMES = {"CSE": "Computer Science", "IT": "Information Technology", "AI&DS": "AI & Data Science",
              "ECE": "Electronics & Comm.", "EEE": "Electrical", "MECH": "Mechanical", "CIVIL": "Civil",
              "CHEM": "Chemical"}
DOC_LABELS = {"OFFER_LETTER": "Offer letter", "NOC": "NOC", "COMPLETION_CERTIFICATE": "Completion certificate"}

# Fictional organisations only.
COMPANIES = [
    ("Nimbus Data Labs", "Mumbai"), ("Kestrel Robotics", "Pune"), ("Bluegrid Energy", "Ahmedabad"),
    ("Orchid Health Systems", "Bengaluru"), ("Tidewater Logistics", "Chennai"), ("Copperleaf Analytics", "Hyderabad"),
    ("Sahyadri Infra Works", "Pune"), ("Lumen Circuits", "Bengaluru"), ("Fernway Software", "Mumbai"),
    ("Arclight Motors", "Chennai"), ("Riverstone Chemicals", "Vadodara"), ("Quillpoint Fintech", "Mumbai"),
    ("Monsoon Cloud Services", "Hyderabad"), ("Saffron Agritech", "Nashik"), ("Granite Structures", "Navi Mumbai"),
    ("Helix Biotech", "Bengaluru"), ("Pinecrest Telecom", "Noida"), ("Vantage Manufacturing", "Aurangabad"),
    ("Lotus Pixel Studios", "Mumbai"), ("Ironbark Steel", "Jamshedpur"), ("Coral Water Solutions", "Goa"),
    ("Northstar Aerospace", "Bengaluru"), ("Marigold Retail Tech", "Delhi"), ("Silverline Power", "Nagpur"),
    ("Banyan Consulting", "Pune"), ("Cobalt Security Labs", "Hyderabad"), ("Driftwood Mobility", "Chennai"),
    ("Evergreen Polymers", "Thane"), ("Ganges Smart Grid", "Kolkata"), ("Hornbill Games", "Pune"),
]
FIRST = ["Aarav", "Diya", "Kabir", "Ananya", "Rohan", "Isha", "Arjun", "Meera", "Vihaan", "Saanvi", "Aditya",
         "Kavya", "Reyansh", "Tara", "Ishaan", "Riya", "Vivaan", "Nisha", "Krish", "Pooja", "Aryan", "Sneha",
         "Dev", "Aditi", "Neel", "Priya", "Yash", "Shruti", "Om", "Zara"]
LAST = ["Sharma", "Patel", "Iyer", "Deshmukh", "Nair", "Reddy", "Kulkarni", "Gupta", "Joshi", "Menon", "Rao",
        "Shah", "Pillai", "Verma", "Bose", "Kapoor", "Chatterjee", "Mehta", "Naidu", "Banerjee"]
MENTOR_LAST = ["Kulkarni", "Raman", "Bhatt", "Sen", "Krishnan", "Malhotra", "Dutta", "Hegde"]

STATUS_COLORS = {"REGISTERED": "#A39E93", "ACTIVE": "#2E5E8C", "COMPLETED": "#3D7A4E"}
DOC_COLORS = {"PENDING": "#A39E93", "SUBMITTED": "#C28A17", "VERIFIED": "#3D7A4E", "REJECTED": "#B03A2E"}
RED, AMBER, GREEN, BLUE, INK = "#B03A2E", "#C28A17", "#3D7A4E", "#2E5E8C", "#1C1B19"


def _gstin(i: int) -> str:
    return f"27AAB{chr(65 + i % 26)}{1000 + i * 37:04d}R1Z{i % 9}"


def _mark(rnd, mu, sd):
    return round(max(0.0, min(100.0, rnd.gauss(mu, sd))), 1)


def schedule_checkpoints(it: core.Internship, mentor_id: str) -> None:
    mid = it.start + timedelta(days=(it.end - it.start).days // 2)
    it.checkpoints = [core.Checkpoint(1, mid, mentor_id), core.Checkpoint(2, it.end, mentor_id)]


def add_review_if_needed(it: core.Internship, cp: core.Checkpoint, today: date | None = None) -> core.Checkpoint | None:
    """BR-04: at most one additional review per internship, due 14 days after the trigger."""
    if cp.kind != "REGULAR" or cp.mark is None:
        return None
    if any(c.kind == "ADDITIONAL_REVIEW" for c in it.checkpoints):
        return None
    if core.needs_additional_review(cp.mark, it.attendance_pct):
        base = max(cp.due, today) if today else cp.due
        review = core.Checkpoint(len(it.checkpoints) + 1, base + timedelta(days=14), cp.mentor_id,
                                 kind="ADDITIONAL_REVIEW")
        it.checkpoints.append(review)
        return review
    return None


def build_db(today: date | None = None) -> dict:
    rnd = random.Random(SEED)
    today = today or date.today()
    companies = [{"company_id": f"C{i + 1:03d}", "name": n, "city": c, "gstin": _gstin(i)}
                 for i, (n, c) in enumerate(COMPANIES)]
    mentors = {}
    for d_i, dept in enumerate(DEPARTMENTS):
        mentors[dept] = [{"mentor_id": f"{dept}-M{j + 1}",
                          "name": f"Dr. {FIRST[(d_i * 4 + j * 7) % len(FIRST)]} {MENTOR_LAST[(d_i + j) % 8]}"}
                         for j in range(4)]
    db = {"today": today, "companies": companies, "mentors": mentors, "internships": {}, "audit": []}

    for dept in DEPARTMENTS:
        for s in range(60):
            sid = f"{dept.replace('&', '')}{s + 1:03d}"
            name = f"{rnd.choice(FIRST)} {rnd.choice(LAST)}"
            comp = rnd.choice(companies)
            dur = rnd.choice([42, 56, 56, 84, 84, 112])
            start = today - timedelta(days=rnd.randint(5, 150))
            it = core.Internship(sid, comp["company_id"], start, start + timedelta(days=dur))
            mentor = mentors[dept][s % 4]["mentor_id"]
            it.attendance_pct = round(max(55.0, min(100.0, rnd.gauss(87, 8))), 1)
            docs = it.documents

            if (today - start).days < 20 and rnd.random() < 0.45:
                # Still waiting on paperwork.
                r = rnd.random()
                docs["OFFER_LETTER"].transition("SUBMITTED", "STUDENT")
                if r < 0.4:
                    docs["NOC"].transition("SUBMITTED", "STUDENT")
                elif r < 0.6:
                    docs["NOC"].transition("SUBMITTED", "STUDENT")
                    docs["NOC"].transition("REJECTED", "PLACEMENT_OFFICER")
                elif r < 0.8:
                    docs["OFFER_LETTER"].transition("VERIFIED", "PLACEMENT_OFFICER")
                it.attendance_pct = 0.0
            else:
                for d in core.MANDATORY_DOCS:
                    docs[d].transition("SUBMITTED", "STUDENT")
                    docs[d].transition("VERIFIED", "PLACEMENT_OFFICER")
                it.approve()
                schedule_checkpoints(it, mentor)
                for cp in list(it.checkpoints):
                    age = (today - cp.due).days
                    if age < 0:
                        continue
                    p_done = 0.55 if age <= 7 else 0.9
                    if rnd.random() < p_done:
                        cp.submit_mark(_mark(rnd, 66, 14), mentor)
                        review = add_review_if_needed(it, cp)
                        if review and (today - review.due).days >= 0 and rnd.random() < 0.7:
                            review.submit_mark(_mark(rnd, 60, 10), mentor)
                if it.end < today:
                    cert = docs["COMPLETION_CERTIFICATE"]
                    r = rnd.random()
                    if r < 0.85:
                        cert.transition("SUBMITTED", "STUDENT")
                        cert.transition("VERIFIED", "PLACEMENT_OFFICER")
                    elif r < 0.95:
                        cert.transition("SUBMITTED", "STUDENT")
                    try:
                        it.complete()
                    except core.ValidationError:
                        pass
            db["internships"][sid] = {"id": sid, "obj": it, "student": name, "dept": dept, "mentor": mentor,
                                      "role": rnd.choice(["Software intern", "Data intern", "Design intern",
                                                          "Site engineer intern", "Research intern",
                                                          "Operations intern"])}
    return db


def get_db() -> dict:
    if "db" not in st.session_state:
        st.session_state.db = build_db()
    return st.session_state.db


def reset_db() -> None:
    st.session_state.pop("db", None)


def audit(db, actor: str, action: str, detail: str) -> None:
    db["audit"].insert(0, {"time": datetime.now().strftime("%d %b %H:%M:%S"), "actor": actor,
                           "action": action, "detail": detail})


# ------------------------------------------------------------------ lookups
def company(db, cid):
    return next(c for c in db["companies"] if c["company_id"] == cid)


def mentor_name(db, mid):
    dept = mid.split("-M")[0]
    return next(m["name"] for m in db["mentors"][dept] if m["mentor_id"] == mid)


def internships_df(db) -> pd.DataFrame:
    today = db["today"]
    rows = []
    for r in db["internships"].values():
        it = r["obj"]
        c = company(db, it.company_id)
        cps = it.checkpoints
        rows.append({
            "ID": r["id"], "Student": r["student"], "Dept": r["dept"], "Company": c["name"], "City": c["city"],
            "Role": r["role"], "Mentor": mentor_name(db, r["mentor"]), "Start": it.start, "End": it.end,
            "Days": (it.end - it.start).days, "Status": it.status,
            "Attendance %": it.attendance_pct if it.status != "REGISTERED" else None,
            "Offer letter": it.documents["OFFER_LETTER"].status, "NOC": it.documents["NOC"].status,
            "Certificate": it.documents["COMPLETION_CERTIFICATE"].status,
            "CP1": next((c.mark for c in cps if c.number == 1), None),
            "CP2": next((c.mark for c in cps if c.number == 2), None),
            "Review": next((c.mark if c.mark is not None else "Pending" for c in cps
                            if c.kind == "ADDITIONAL_REVIEW"), None),
            "Overdue": sum(1 for c in cps if c.is_overdue(today)),
        })
    return pd.DataFrame(rows)


def checkpoints_df(db) -> pd.DataFrame:
    today = db["today"]
    rows = []
    for r in db["internships"].values():
        it = r["obj"]
        for c in it.checkpoints:
            late = (today - c.due).days
            rows.append({
                "Internship": r["id"], "Student": r["student"], "Dept": r["dept"], "Mentor ID": c.mentor_id,
                "Mentor": mentor_name(db, c.mentor_id),
                "Checkpoint": "Additional review" if c.kind == "ADDITIONAL_REVIEW" else f"Checkpoint {c.number}",
                "Kind": c.kind, "Due": c.due, "Status": c.status, "Mark": c.mark, "Locked": c.locked,
                "Due yet": late >= 0, "Days late": late if (c.status == "PENDING" and late > 0) else 0,
                "Overdue": c.is_overdue(today), "_obj": c, "_it": it,
            })
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ metrics (M1 to M8)
def metrics(db, dept: str | None = None) -> dict:
    today = db["today"]
    recs = [r for r in db["internships"].values() if dept in (None, r["dept"])]
    its = [r["obj"] for r in recs]
    cps = [c for it in its for c in it.checkpoints]
    submitted_docs = [d for it in its for d in it.documents.values() if d.status == "SUBMITTED"]
    all_docs_touched = [d for it in its for d in it.documents.values() if d.status != "PENDING"]
    evaluated = [c for c in cps if c.status == "EVALUATED"]
    turnaround = []
    return {
        "internships": len(its),
        "active": sum(1 for i in its if i.status == "ACTIVE"),
        "registered": sum(1 for i in its if i.status == "REGISTERED"),
        "completed": sum(1 for i in its if i.status == "COMPLETED"),
        "completion_rate": core.completion_rate(its),
        "pending_rate": core.evaluation_pending_rate(cps, today),
        "overdue": core.overdue_count(cps, today),
        "due": sum(1 for c in cps if c.due <= today),
        "pending_due": sum(1 for c in cps if c.due <= today and c.status == "PENDING"),
        "doc_backlog": len(submitted_docs),
        "doc_backlog_rate": round(100 * len(submitted_docs) / len(all_docs_touched), 1) if all_docs_touched else 0.0,
        "reviews": sum(1 for c in cps if c.kind == "ADDITIONAL_REVIEW"),
        "review_rate": round(100 * sum(1 for c in cps if c.kind == "ADDITIONAL_REVIEW") / len(its), 1) if its else 0.0,
        "evaluated": len(evaluated),
        "corrections": sum(1 for a in db["audit"] if a["action"] == "Mark corrected"
                           and (dept is None or a["detail"].startswith(dept.replace("&", "")))),
        "mean_mark": round(sum(c.mark for c in evaluated) / len(evaluated), 1) if evaluated else None,
        "turnaround": turnaround,
    }


# ------------------------------------------------------------------ look and feel
RULE = "#8A8475"  # reference lines: visible on light and dark backgrounds


def page_header(title: str, intro: str) -> None:
    st.title(title)
    st.markdown(intro)


def style() -> None:
    st.markdown("""
<style>
[data-testid="stMetricValue"] { font-family: 'Archivo Narrow', sans-serif; font-weight: 700; font-size: 2.4rem; }
[data-testid="stSidebarNav"] a span { font-size: 0.92rem; }
[data-testid="stSidebar"] hr { border-color: currentColor; opacity: .35; }
.block-container { padding-top: 2.6rem; max-width: 1180px; }
.sites-kicker { font-size: .8rem; letter-spacing: .08em; text-transform: uppercase; opacity: .7; margin-bottom: -.4rem; }
.sites-note { opacity: .72; font-size: .88rem; }
.pill { display:inline-block; padding: 1px 9px; border-radius: 999px; font-size: .78rem; font-weight: 600; color: white; }
</style>""", unsafe_allow_html=True)


def pill(text: str, color: str) -> str:
    return f'<span class="pill" style="background:{color}">{text}</span>'


def doc_pill(status: str) -> str:
    return pill(status.title(), DOC_COLORS[status])
