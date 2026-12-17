"""
Student Internship Tracking and Evaluation System (SITES) - core rules prototype.
Case Study 155, Software Engineering & Project Management.

This module implements the business rules from the SRS so they can be tested
automatically. It is a reference prototype, not the production system.
"""
from dataclasses import dataclass, field
from datetime import date
import math
import re

# ---------------------------------------------------------------- constants
MIN_DURATION_DAYS = 28      # BR-01: at least 4 weeks
MAX_DURATION_DAYS = 168     # BR-01: at most 24 weeks
MIN_MARK, MAX_MARK = 0, 100  # BR-02
REVIEW_MARK_THRESHOLD = 40   # BR-04: score below this triggers an additional review
MIN_ATTENDANCE_PCT = 75      # BR-04 / BR-06
OVERDUE_AFTER_DAYS = 7       # BR-07

MANDATORY_DOCS = ("OFFER_LETTER", "NOC")
COMPLETION_DOCS = ("COMPLETION_CERTIFICATE",)


class ValidationError(ValueError):
    """Raised when input breaks a business rule."""


# ---------------------------------------------------------------- BR-01 duration
def validate_duration(start: date, end: date) -> int:
    if end <= start:
        raise ValidationError("End date must be after start date")
    days = (end - start).days
    if days < MIN_DURATION_DAYS:
        raise ValidationError(f"Duration {days} days is below the {MIN_DURATION_DAYS}-day minimum")
    if days > MAX_DURATION_DAYS:
        raise ValidationError(f"Duration {days} days exceeds the {MAX_DURATION_DAYS}-day maximum")
    return days


# ---------------------------------------------------------------- BR-02 marks
def validate_mark(value) -> float:
    if isinstance(value, bool):
        raise ValidationError("Mark must be numeric")
    try:
        mark = float(value)
    except (TypeError, ValueError):
        raise ValidationError("Mark must be numeric")
    if math.isnan(mark) or not (MIN_MARK <= mark <= MAX_MARK):
        raise ValidationError(f"Mark must be between {MIN_MARK} and {MAX_MARK}")
    if round(mark, 2) != mark:
        raise ValidationError("Mark may have at most 2 decimal places")
    return mark


# ---------------------------------------------------------------- BR-03 document status
DOC_TRANSITIONS = {
    "PENDING": {"SUBMITTED"},
    "SUBMITTED": {"VERIFIED", "REJECTED"},
    "REJECTED": {"SUBMITTED"},      # resubmission
    "VERIFIED": set(),              # terminal
}


@dataclass
class Document:
    doc_type: str
    status: str = "PENDING"
    history: list = field(default_factory=list)

    def transition(self, new_status: str, actor_role: str) -> None:
        if new_status not in DOC_TRANSITIONS.get(self.status, set()):
            raise ValidationError(f"Illegal document transition {self.status} -> {new_status}")
        if new_status in ("VERIFIED", "REJECTED") and actor_role != "PLACEMENT_OFFICER":
            raise ValidationError("Only a Placement Officer can verify or reject documents")
        if new_status == "SUBMITTED" and actor_role != "STUDENT":
            raise ValidationError("Only the student can submit a document")
        self.history.append((self.status, new_status, actor_role))
        self.status = new_status


# ---------------------------------------------------------------- internship lifecycle
@dataclass
class Internship:
    student_id: str
    company_id: str
    start: date
    end: date
    status: str = "REGISTERED"
    documents: dict = field(default_factory=dict)
    attendance_pct: float = 0.0
    checkpoints: list = field(default_factory=list)

    def __post_init__(self):
        validate_duration(self.start, self.end)
        for d in MANDATORY_DOCS + COMPLETION_DOCS:
            self.documents.setdefault(d, Document(d))

    def _verified(self, names) -> bool:
        return all(self.documents[n].status == "VERIFIED" for n in names)

    def approve(self) -> None:
        if self.status != "REGISTERED":
            raise ValidationError("Only a registered internship can be approved")
        if not self._verified(MANDATORY_DOCS):
            raise ValidationError("Offer letter and NOC must be verified before approval")
        self.status = "ACTIVE"

    def complete(self) -> None:
        if self.status != "ACTIVE":
            raise ValidationError("Only an active internship can be completed")
        if not self._verified(COMPLETION_DOCS):
            raise ValidationError("Completion certificate must be verified")
        if self.attendance_pct < MIN_ATTENDANCE_PCT:
            raise ValidationError(f"Attendance below {MIN_ATTENDANCE_PCT}%")
        if not self.checkpoints or any(c.status != "EVALUATED" for c in self.checkpoints):
            raise ValidationError("All evaluation checkpoints must be evaluated")
        self.status = "COMPLETED"


# ---------------------------------------------------------------- BR-02/04/07 checkpoints
@dataclass
class Checkpoint:
    number: int
    due: date
    mentor_id: str
    kind: str = "REGULAR"          # REGULAR or ADDITIONAL_REVIEW
    status: str = "PENDING"
    mark: float = None
    locked: bool = False

    def submit_mark(self, value, mentor_id: str) -> float:
        if mentor_id != self.mentor_id:
            raise ValidationError("Only the assigned mentor can enter marks")
        if self.locked:
            raise ValidationError("Marks are locked; a correction request is required")
        self.mark = validate_mark(value)
        self.status = "EVALUATED"
        self.locked = True
        return self.mark

    def correct_mark(self, value, approver_role: str, reason: str) -> float:
        if approver_role != "PLACEMENT_OFFICER":
            raise ValidationError("Only a Placement Officer can approve a correction")
        if not reason or not reason.strip():
            raise ValidationError("A correction reason is mandatory for the audit log")
        self.mark = validate_mark(value)
        return self.mark

    def is_overdue(self, today: date) -> bool:
        return self.status == "PENDING" and (today - self.due).days > OVERDUE_AFTER_DAYS


def needs_additional_review(mark: float, attendance_pct: float) -> bool:
    """BR-04: a low score or low attendance triggers one additional review checkpoint."""
    return mark < REVIEW_MARK_THRESHOLD or attendance_pct < MIN_ATTENDANCE_PCT


# ---------------------------------------------------------------- BR-05 duplicate companies
_SUFFIXES = r"\b(private|pvt|limited|ltd|llp|inc|technologies|technology|tech|solutions|co)\b"


def normalise_company(name: str) -> str:
    s = name.lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(_SUFFIXES, " ", s)
    return re.sub(r"\s+", " ", s).strip()


def find_duplicate(new: dict, existing: list):
    """Return the matching record, or None. Match on GSTIN, or on normalised name + city."""
    for rec in existing:
        if new.get("gstin") and rec.get("gstin") and new["gstin"].upper() == rec["gstin"].upper():
            return rec
        if (normalise_company(new["name"]) == normalise_company(rec["name"])
                and new.get("city", "").strip().lower() == rec.get("city", "").strip().lower()):
            return rec
    return None


# ---------------------------------------------------------------- estimation
def planned_checkpoints(departments=8, students=60, checkpoints=2, review_rate=0.10):
    total_students = departments * students
    base = total_students * checkpoints
    additional = math.ceil(total_students * review_rate)
    return {"students": total_students, "base": base, "additional": additional,
            "total": base + additional}


# ---------------------------------------------------------------- scheduling (CPM)
def critical_path(tasks: dict):
    """tasks: name -> (duration, [predecessors]); must be given in topological order."""
    es, ef = {}, {}
    for t, (d, preds) in tasks.items():
        es[t] = max((ef[p] for p in preds), default=0)
        ef[t] = es[t] + d
    finish = max(ef.values())
    succ = {t: [s for s, (_, ps) in tasks.items() if t in ps] for t in tasks}
    ls, lf = {}, {}
    for t in reversed(list(tasks)):
        lf[t] = min((ls[s] for s in succ[t]), default=finish)
        ls[t] = lf[t] - tasks[t][0]
    slack = {t: ls[t] - es[t] for t in tasks}
    path = [t for t in tasks if slack[t] == 0]
    return {"duration": finish, "es": es, "ef": ef, "ls": ls, "lf": lf,
            "slack": slack, "critical": path}


PROJECT_TASKS = {
    "Requirements": (5, []),
    "Student Module": (6, ["Requirements"]),
    "Company Module": (5, ["Requirements"]),
    "Evaluation Module": (8, ["Student Module", "Company Module"]),
    "Report Module": (6, ["Evaluation Module"]),
    "Testing": (5, ["Report Module"]),
}


# ---------------------------------------------------------------- risk
def rank_risks(risks):
    """Exposure = P x I. Ties broken by higher impact (the worse outcome if it happens)."""
    scored = [dict(r, exposure=round(r["p"] * r["i"], 2)) for r in risks]
    return sorted(scored, key=lambda r: (-r["exposure"], -r["i"]))


PROJECT_RISKS = [
    {"id": "R1", "name": "Missing internship documents", "p": 0.5, "i": 6},
    {"id": "R2", "name": "Incorrect evaluation marks", "p": 0.3, "i": 8},
    {"id": "R3", "name": "Delayed mentor feedback", "p": 0.6, "i": 5},
    {"id": "R4", "name": "Duplicate company records", "p": 0.3, "i": 5},
]


# ---------------------------------------------------------------- monitoring metrics
def completion_rate(internships) -> float:
    if not internships:
        return 0.0
    done = sum(1 for i in internships if i.status == "COMPLETED")
    return round(100 * done / len(internships), 1)


def evaluation_pending_rate(checkpoints, today: date) -> float:
    due = [c for c in checkpoints if c.due <= today]
    if not due:
        return 0.0
    pending = sum(1 for c in due if c.status == "PENDING")
    return round(100 * pending / len(due), 1)


def overdue_count(checkpoints, today: date) -> int:
    return sum(1 for c in checkpoints if c.is_overdue(today))
