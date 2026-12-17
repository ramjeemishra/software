"""Draws every diagram for the Case Study 155 report into ../diagrams/ as PNG."""
import os
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Ellipse, Rectangle, Polygon, Circle, FancyArrowPatch
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "diagrams")
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.join(HERE, "..", "prototype"))
from ims_core import critical_path, PROJECT_TASKS, rank_risks, PROJECT_RISKS, planned_checkpoints  # noqa

INK = "#1F2D3D"
LINE = "#3B4A5A"
FILL = "#EEF3F8"
FILL2 = "#FFFFFF"
ACCENT = "#2E5E8C"
CRIT = "#B03A2E"
CRIT_FILL = "#FBECEA"
MUTED = "#6B7785"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK})


def canvas(w, h, xmax=100, ymax=100):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, ymax)
    ax.axis("off")
    return fig, ax


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", name)


def rbox(ax, cx, cy, w, h, text, fc=FILL, ec=LINE, fs=9, bold=False, r=1.2, lw=1.2, color=INK):
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fc, ec=ec, lw=lw, zorder=3))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, zorder=4, color=color,
            fontweight="bold" if bold else "normal", linespacing=1.25)


def arrow(ax, pts, color=LINE, lw=1.1, dashed=False, head=True, label=None, lpos=None, lfs=8, zorder=2):
    xs, ys = zip(*pts)
    ls = (0, (4, 3)) if dashed else "-"
    if len(pts) > 2:
        ax.plot(xs[:-1], ys[:-1], color=color, lw=lw, ls=ls, zorder=zorder)
    ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle="-|>" if head else "-", mutation_scale=11,
                                 color=color, lw=lw, linestyle=ls, zorder=zorder, shrinkA=0, shrinkB=0))
    if label:
        lx, ly = lpos if lpos else ((xs[-2] + xs[-1]) / 2, (ys[-2] + ys[-1]) / 2)
        ax.text(lx, ly, label, fontsize=lfs, ha="center", va="center", color=MUTED, zorder=5,
                bbox=dict(fc="white", ec="none", pad=1))


# ===================================================================== USE CASE
def stick(ax, x, y, name):
    ax.add_patch(Circle((x, y + 4.2), 1.3, fc="white", ec=INK, lw=1.2, zorder=3))
    ax.plot([x, x], [y + 2.9, y - 0.6], color=INK, lw=1.2)
    ax.plot([x - 2.2, x + 2.2], [y + 1.8, y + 1.8], color=INK, lw=1.2)
    ax.plot([x, x - 1.8], [y - 0.6, y - 3.4], color=INK, lw=1.2)
    ax.plot([x, x + 1.8], [y - 0.6, y - 3.4], color=INK, lw=1.2)
    ax.text(x, y - 5.2, name, ha="center", va="top", fontsize=9, fontweight="bold")


def usecase():
    fig, ax = canvas(11, 9.5)
    ax.add_patch(Rectangle((22, 6), 56, 90, fc="#FAFCFE", ec=INK, lw=1.4))
    ax.text(50, 93.5, "Student Internship Tracking & Evaluation System", ha="center", fontsize=10.5, fontweight="bold")
    W, H = 22, 6
    L = {"UC01": (38, 86, "UC01 Register\nInternship"), "UC02": (38, 76, "UC02 Upload\nDocuments"),
         "UC03": (38, 66, "UC03 View Progress\n& Marks"), "UC04": (38, 52, "UC04 Submit Checkpoint\nEvaluation"),
         "UC05": (38, 40, "UC05 Schedule\nAdditional Review"), "UC06": (38, 24, "UC06 Submit Attendance\n& Feedback"),
         "UC07": (62, 86, "UC07 Verify\nDocuments"), "UC08": (62, 76, "UC08 Manage\nCompany Records"),
         "UC09": (62, 66, "UC09 Check\nDuplicate Company"), "UC10": (62, 56, "UC10 Assign\nMentor"),
         "UC11": (62, 44, "UC11 Monitor Dashboard\n& Reports"), "UC12": (62, 32, "UC12 Send Reminders\n& Escalations"),
         "UC13": (62, 14, "UC13 Manage Users\n& Departments")}
    for k, (x, y, t) in L.items():
        ax.add_patch(Ellipse((x, y), W, H, fc=FILL, ec=ACCENT, lw=1.2, zorder=3))
        ax.text(x, y, t, ha="center", va="center", fontsize=7.8, zorder=4, linespacing=1.15)
    actors = {"Student": (8, 78), "Faculty Mentor": (8, 50), "Company\nSupervisor": (8, 22),
              "Placement\nOfficer": (92, 66), "Administrator": (92, 14)}
    for n, (x, y) in actors.items():
        stick(ax, x, y, n)
    links = {"Student": ["UC01", "UC02", "UC03"], "Faculty Mentor": ["UC03", "UC04"], "Company\nSupervisor": ["UC06"],
             "Placement\nOfficer": ["UC07", "UC08", "UC10", "UC11", "UC12"], "Administrator": ["UC13"]}
    for a, ucs in links.items():
        ax0, ay0 = actors[a]
        for u in ucs:
            ux, uy, _ = L[u]
            sx = ax0 + (3 if ax0 < 50 else -3)
            ex = ux - W / 2 if ax0 < 50 else ux + W / 2
            ax.plot([sx, ex], [ay0 + 1.5, uy], color=LINE, lw=1, zorder=2)
    # include / extend
    arrow(ax, [(62, 76 - H / 2), (62, 66 + H / 2)], dashed=True, label="«include»", lpos=(70.5, 71))
    arrow(ax, [(38, 40 + H / 2), (38, 52 - H / 2)], dashed=True, label="«extend»\n[mark < 40 or\nattendance < 75%]",
          lpos=(29.5, 46), lfs=7)
    arrow(ax, [(38 + W / 2, 52), (62 - W / 2, 32)], dashed=True, label="«include»", lpos=(56.5, 47))
    save(fig, "uml_usecase.png")


# ===================================================================== CLASS
def cls(ax, x, y, w, name, attrs, ops, abstract=False):
    lh = 2.25
    h = lh * (1.4 + len(attrs) + len(ops)) + 1.6
    top = y
    ax.add_patch(Rectangle((x, top - h), w, h, fc=FILL2, ec=INK, lw=1.2, zorder=3))
    ax.add_patch(Rectangle((x, top - lh * 1.4 - 0.4), w, lh * 1.4 + 0.4, fc="#DCE7F2", ec=INK, lw=1.2, zorder=3))
    ax.text(x + w / 2, top - lh * 0.75, name, ha="center", va="center", fontsize=8.8, fontweight="bold",
            style="italic" if abstract else "normal", zorder=4)
    yy = top - lh * 1.4 - 0.4
    for a in attrs:
        yy -= lh
        ax.text(x + 0.8, yy + 0.5, a, fontsize=7.4, va="center", zorder=4, family="DejaVu Sans Mono")
    yy -= 0.8
    ax.plot([x, x + w], [yy, yy], color=INK, lw=1, zorder=4)
    for o in ops:
        yy -= lh
        ax.text(x + 0.8, yy + 0.5, o, fontsize=7.4, va="center", zorder=4, family="DejaVu Sans Mono")
    return {"l": x, "r": x + w, "t": top, "b": top - h, "cx": x + w / 2, "cy": top - h / 2}


def class_diagram():
    fig, ax = canvas(15, 11.5, 150, 115)
    B = {}
    B["User"] = cls(ax, 58, 114, 30, "«abstract» User", ["- userId: String", "- name: String", "- email: String",
                                                           "- role: Role"], ["+ login(): Session"], True)
    B["Student"] = cls(ax, 2, 92, 30, "Student", ["- rollNo: String", "- semester: int"],
                       ["+ registerInternship()", "+ uploadDocument()"])
    B["Mentor"] = cls(ax, 38, 92, 30, "FacultyMentor", ["- employeeId: String", "- maxLoad: int"],
                      ["+ submitEvaluation()", "+ viewMentees()"])
    B["Officer"] = cls(ax, 78, 92, 30, "PlacementOfficer", ["- officeId: String"],
                       ["+ verifyDocument()", "+ approveInternship()", "+ generateReport()"])
    B["Supervisor"] = cls(ax, 116, 92, 32, "CompanySupervisor", ["- designation: String", "- phone: String"],
                          ["+ submitAttendance()", "+ submitFeedback()"])
    B["Department"] = cls(ax, 2, 62, 26, "Department", ["- deptId: String", "- name: String"], ["+ students()"])
    B["Internship"] = cls(ax, 44, 64, 40, "Internship", ["- internshipId: String", "- startDate: Date",
                                                          "- endDate: Date", "- status: InternshipStatus",
                                                          "- attendancePct: float"],
                          ["+ durationDays(): int", "+ approve()", "+ complete()"])
    B["Company"] = cls(ax, 116, 62, 32, "Company", ["- companyId: String", "- name: String", "- city: String",
                                                     "- gstin: String"], ["+ isDuplicateOf(c): bool"])
    B["Document"] = cls(ax, 2, 28, 34, "Document", ["- docId: String", "- type: DocType",
                                                    "- status: DocStatus", "- fileRef: String"],
                        ["+ transition(to, actor)"])
    B["Attendance"] = cls(ax, 42, 28, 30, "AttendanceRecord", ["- weekNo: int", "- daysPresent: int",
                                                               "- daysTotal: int"], ["+ percent(): float"])
    B["Checkpoint"] = cls(ax, 78, 28, 34, "EvaluationCheckpoint", ["- number: int", "- kind: CheckpointKind",
                                                                   "- dueDate: Date", "- mark: float",
                                                                   "- status: EvalStatus", "- locked: bool"],
                          ["+ submitMark(m, mentor)", "+ isOverdue(today): bool"])
    B["Notification"] = cls(ax, 122, 28, 26, "Notification", ["- notifId: String", "- message: String",
                                                              "- channel: Channel", "- sentAt: DateTime"],
                            ["+ send()"])

    def tri_up(x, y):
        ax.add_patch(Polygon([(x - 1.4, y - 2.2), (x + 1.4, y - 2.2), (x, y)], fc="white", ec=INK, lw=1.1, zorder=5))

    u = B["User"]
    junction = u["b"] - 5
    tri_up(u["cx"], u["b"])
    ax.plot([u["cx"], u["cx"]], [u["b"] - 2.2, junction], color=INK, lw=1.1)
    xs = [B[k]["cx"] for k in ("Student", "Mentor", "Officer", "Supervisor")]
    ax.plot([min(xs), max(xs)], [junction, junction], color=INK, lw=1.1)
    for k in ("Student", "Mentor", "Officer", "Supervisor"):
        ax.plot([B[k]["cx"], B[k]["cx"]], [junction, B[k]["t"]], color=INK, lw=1.1)

    def assoc(p1, p2, m1, m2, label=None, diamond=None, lpos=None, d=4.8):
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=INK, lw=1.1, zorder=2)
        if diamond:
            dx, dy = p2[0] - p1[0], p2[1] - p1[1]
            n = np.hypot(dx, dy)
            ux, uy = dx / n, dy / n
            px, py = -uy, ux
            pts = [p1, (p1[0] + ux * 1.7 + px * 1, p1[1] + uy * 1.7 + py * 1),
                   (p1[0] + ux * 3.4, p1[1] + uy * 3.4), (p1[0] + ux * 1.7 - px * 1, p1[1] + uy * 1.7 - py * 1)]
            ax.add_patch(Polygon(pts, fc=INK, ec=INK, zorder=5))
        for (x, y), m, other in ((p1, m1, p2), (p2, m2, p1)):
            dx, dy = other[0] - x, other[1] - y
            n = np.hypot(dx, dy)
            ax.text(x + dx / n * (d if (x, y) == p2 or not diamond else 7) + 1.4, y + dy / n * (d if (x, y) == p2 or not diamond else 7) + 0.6, m, fontsize=7.6, color=ACCENT, zorder=6)
        if label:
            lx, ly = lpos or ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
            ax.text(lx, ly, label, fontsize=7.4, color=MUTED, ha="center", style="italic", zorder=6,
                    bbox=dict(fc="white", ec="none", pad=0.6))

    I = B["Internship"]
    S, D, C, M, SV = B["Student"], B["Department"], B["Company"], B["Mentor"], B["Supervisor"]
    assoc((D["cx"], D["t"]), (S["cx"] - 6, S["b"]), "1", "*", "enrols")
    assoc((S["cx"] + 6, S["b"]), (I["l"], I["t"] - 4), "1", "0..*", "registers")
    assoc((M["cx"], M["b"]), (I["cx"] - 4, I["t"]), "1", "0..*", "mentors")
    assoc((C["l"], C["cy"] + 4), (I["r"], I["cy"] + 4), "1", "0..*", "hosts")
    assoc((SV["cx"], SV["b"]), (C["cx"], C["t"]), "*", "1", "works at")
    assoc((I["l"] + 6, I["b"]), (B["Document"]["cx"], B["Document"]["t"]), "1", "1..*", diamond=True)
    assoc((I["cx"], I["b"]), (B["Attendance"]["cx"], B["Attendance"]["t"]), "1", "0..*", diamond=True)
    assoc((I["r"] - 6, I["b"]), (B["Checkpoint"]["cx"], B["Checkpoint"]["t"]), "1", "2..3", diamond=True)
    ck, nt = B["Checkpoint"], B["Notification"]
    yy = nt["t"] - 10
    ax.plot([ck["r"], nt["l"]], [yy, yy], color=INK, lw=1.1)
    ax.text((ck["r"] + nt["l"]) / 2, yy + 1.2, "triggers", fontsize=7.4, color=MUTED, ha="center", style="italic")
    ax.text(ck["r"] + 0.6, yy - 2.2, "1", fontsize=7.6, color=ACCENT)
    ax.text(nt["l"] - 0.6, yy - 2.2, "0..*", fontsize=7.6, color=ACCENT, ha="right")
    ax.text(2, 1.5, "◆ composition: documents, attendance and checkpoints exist only within their internship.   "
            "Checkpoints: 2 regular + 0..1 additional review.", fontsize=7.6, color=MUTED)
    save(fig, "uml_class.png")


# ===================================================================== SEQUENCE
def sequence(name, parts, msgs, frames=(), h=10.5):
    """msgs: (from, to, text, kind) with kind msg|ret, or ("gap", label) to open a frame.
    frames: (gap_index, last_msg_index, col0, col1) using indices into msgs (1-based)."""
    n = len(parts)
    fig, ax = canvas(13, h, 130, 100)
    xs = [11 + i * (108 / (n - 1)) for i in range(n)]
    top = 95
    for x, p in zip(xs, parts):
        rbox(ax, x, top, 17, 5.5, p, fc="#DCE7F2", fs=8.3, bold=True, r=0.6)
    bottom = 3
    for x in xs:
        ax.plot([x, x], [top - 2.75, bottom], color=MUTED, lw=0.9, ls=(0, (4, 3)), zorder=1)
    units = sum(1.15 if m[0] == "gap" else 0.5 if m[0] == "end" else 1 for m in msgs) + 0.6
    step = (top - 9 - bottom) / units
    y = top - 8
    ys, num, labels = [], 0, {}
    for k, m in enumerate(msgs, 1):
        if m[0] == "gap":
            ys.append(y + 0.6)
            labels[k] = m[1]
            y -= step * 1.15
            continue
        if m[0] == "end":
            ys.append(y + step * 0.45)
            y -= step * 0.5
            continue
        a, b, text, kind = m
        num += 1
        xa, xb = xs[a], xs[b]
        lab = f"{num}. {text}"
        if a == b:
            ax.plot([xa, xa + 5, xa + 5], [y + 0.6, y + 0.6, y - 1.6], color=INK, lw=1)
            arrow(ax, [(xa + 5, y - 1.6), (xa + 0.3, y - 1.6)], color=INK, lw=1)
            ax.text(xa + 6, y - 0.4, lab, fontsize=7.6, va="center")
        else:
            arrow(ax, [(xa, y), (xb, y)], color=INK, lw=1, dashed=(kind == "ret"))
            ax.text((xa + xb) / 2, y + 0.9, lab, fontsize=7.6, ha="center", va="bottom")
        ys.append(y)
        y -= step
    for (g, last, c0, c1) in frames:
        y0, y1 = ys[g - 1], ys[last - 1]
        x0, x1 = xs[c0] - 6, xs[c1] + 8
        label = labels[g]
        tw = 2.0 + 0.8 * len(label)
        ax.add_patch(Rectangle((x0, y1), x1 - x0, y0 - y1, fc="none", ec=ACCENT, lw=1.1, zorder=0))
        ax.add_patch(Polygon([(x0, y0), (x0 + tw, y0), (x0 + tw, y0 - 1.6), (x0 + tw - 1.5, y0 - 2.8), (x0, y0 - 2.8)],
                             fc="#DCE7F2", ec=ACCENT, lw=1, zorder=1))
        ax.text(x0 + 0.8, y0 - 1.4, label, fontsize=7.4, va="center", color=ACCENT, fontweight="bold")
    save(fig, name)


def sequences():
    sequence("uml_sequence_registration.png",
             ["Student", "Web Portal", "Internship\nService", "Company\nService", "Database", "Placement\nOfficer"],
             [(0, 1, "Fill registration form", "msg"),
              (1, 2, "registerInternship(details)", "msg"),
              (2, 2, "validateDuration(start, end)", "msg"),
              ("gap", "opt [duration invalid]"),
              (2, 1, "error: duration must be 28–168 days", "ret"),
              ("end",),
              (2, 3, "findOrCreate(company)", "msg"),
              (3, 4, "query by GSTIN / name + city", "msg"),
              (4, 3, "match | none", "ret"),
              ("gap", "opt [no match]"),
              (3, 4, "insert new company", "msg"),
              ("end",),
              (3, 2, "companyId", "ret"),
              (2, 4, "save internship (REGISTERED)", "msg"),
              (2, 1, "registrationId + document checklist", "ret"),
              (0, 1, "Upload offer letter & NOC", "msg"),
              (1, 2, "attachDocuments() → SUBMITTED", "msg"),
              (2, 5, "notify: verification pending", "msg"),
              (5, 2, "verify(docs) → VERIFIED", "msg"),
              (2, 2, "approve() → ACTIVE, assign mentor", "msg"),
              (2, 1, "approval notice", "ret"),
              (1, 0, "Internship active", "ret")],
             frames=[(4, 6, 1, 2), (10, 12, 3, 4)], h=12)
    sequence("uml_sequence_evaluation.png",
             ["Faculty\nMentor", "Web Portal", "Evaluation\nService", "Database", "Notification\nService", "Student"],
             [(4, 0, "Reminder: checkpoint due", "msg"),
              (0, 1, "Open pending checkpoints", "msg"),
              (1, 2, "getPending(mentorId)", "msg"),
              (2, 3, "SELECT status = PENDING", "msg"),
              (3, 2, "checkpoint list", "ret"),
              (2, 1, "pending list", "ret"),
              (0, 1, "Enter marks + remarks", "msg"),
              (1, 2, "submitMark(cpId, mark)", "msg"),
              (2, 2, "validate: 0–100, assigned mentor", "msg"),
              ("gap", "opt [validation fails]"),
              (2, 1, "error: reject input", "ret"),
              ("end",),
              (2, 3, "save mark, lock, EVALUATED", "msg"),
              (2, 2, "needsAdditionalReview()", "msg"),
              ("gap", "opt [mark < 40 or attendance < 75%]"),
              (2, 3, "create ADDITIONAL_REVIEW checkpoint", "msg"),
              ("end",),
              (2, 4, "notify(student, result)", "msg"),
              (4, 5, "Marks published", "msg"),
              (2, 1, "confirmation", "ret")],
             frames=[(10, 12, 1, 2), (15, 17, 2, 3)], h=12)


# ===================================================================== ACTIVITY
def node_start(ax, x, y):
    ax.add_patch(Circle((x, y), 1.4, fc=INK, ec=INK, zorder=4))


def node_end(ax, x, y):
    ax.add_patch(Circle((x, y), 1.8, fc="white", ec=INK, lw=1.3, zorder=4))
    ax.add_patch(Circle((x, y), 1.1, fc=INK, ec=INK, zorder=5))


def diamond(ax, x, y, text, w=20, h=7):
    ax.add_patch(Polygon([(x, y + h / 2), (x + w / 2, y), (x, y - h / 2), (x - w / 2, y)], fc="#FFF7E6",
                         ec="#B7791F", lw=1.2, zorder=3))
    ax.text(x, y, text, ha="center", va="center", fontsize=7.6, zorder=4, linespacing=1.1)


def activity_registration():
    fig, ax = canvas(9, 12.5, 90, 125)
    X = 40
    node_start(ax, X, 121)
    steps = [(113, "Student logs in"), (104, "Enter internship details\n(company, dates, role)")]
    for y, t in steps:
        rbox(ax, X, y, 30, 5.5 if "\n" not in t else 6.5, t, fs=8)
    arrow(ax, [(X, 119.6), (X, 115.75)])
    arrow(ax, [(X, 110.25), (X, 107.25)])
    diamond(ax, X, 94, "Duration\n28–168 days?")
    arrow(ax, [(X, 100.75), (X, 97.5)])
    rbox(ax, 74, 94, 22, 6, "Show validation\nerror", fs=8, fc="#FDECEA", ec=CRIT)
    arrow(ax, [(X + 10, 94), (63, 94)], label="no")
    arrow(ax, [(74, 97), (74, 104), (X + 15, 104)])
    diamond(ax, X, 82, "Company\nalready exists?")
    arrow(ax, [(X, 90.5), (X, 85.5)], label="yes", lpos=(X + 3, 88))
    rbox(ax, 13, 72, 22, 6.5, "Create company\n(duplicate check)", fs=8)
    rbox(ax, 66, 72, 22, 6.5, "Link existing\ncompany", fs=8)
    arrow(ax, [(X - 10, 82), (13, 82), (13, 75.25)], label="no", lpos=(21, 82))
    arrow(ax, [(X + 10, 82), (66, 82), (66, 75.25)], label="yes", lpos=(58, 82))
    ax.add_patch(Polygon([(X, 66.5), (X + 2, 64.5), (X, 62.5), (X - 2, 64.5)], fc="white", ec=INK, zorder=4))
    arrow(ax, [(13, 68.75), (13, 64.5), (X - 2, 64.5)])
    arrow(ax, [(66, 68.75), (66, 64.5), (X + 2, 64.5)])
    rbox(ax, X, 56, 30, 6.5, "Upload offer letter & NOC\n(status: SUBMITTED)", fs=8)
    arrow(ax, [(X, 62.5), (X, 59.25)])
    rbox(ax, X, 46, 30, 5.5, "Placement Officer reviews", fs=8)
    arrow(ax, [(X, 52.75), (X, 48.75)])
    diamond(ax, X, 36, "Documents\nvalid?")
    arrow(ax, [(X, 43.25), (X, 39.5)])
    rbox(ax, 74, 36, 22, 6.5, "Reject with reason\n(REJECTED)", fs=8, fc="#FDECEA", ec=CRIT)
    arrow(ax, [(X + 10, 36), (63, 36)], label="no")
    arrow(ax, [(74, 39.25), (74, 56), (X + 15, 56)], label="resubmit", lpos=(78.5, 48))
    rbox(ax, X, 25, 30, 6.5, "Mark VERIFIED and\nassign faculty mentor", fs=8)
    arrow(ax, [(X, 32.5), (X, 28.25)], label="yes", lpos=(X + 3, 30.5))
    rbox(ax, X, 14, 30, 6.5, "Internship ACTIVE;\nschedule checkpoints", fs=8)
    arrow(ax, [(X, 21.75), (X, 17.25)])
    node_end(ax, X, 5)
    arrow(ax, [(X, 10.75), (X, 6.8)])
    save(fig, "uml_activity_registration.png")


def activity_evaluation():
    fig, ax = canvas(9.5, 13, 95, 130)
    X = 42
    node_start(ax, X, 126)
    rbox(ax, X, 118, 30, 5.5, "Checkpoint due date reached", fs=8)
    arrow(ax, [(X, 124.6), (X, 120.75)])
    rbox(ax, X, 109, 30, 5.5, "Notify mentor", fs=8)
    arrow(ax, [(X, 115.25), (X, 111.75)])
    diamond(ax, X, 99, "Submitted within\n7 days of due?", w=22)
    arrow(ax, [(X, 106.25), (X, 102.5)])
    rbox(ax, 79, 99, 24, 6.5, "Flag OVERDUE;\nescalate to officer", fs=8, fc="#FDECEA", ec=CRIT)
    arrow(ax, [(X + 11, 99), (67, 99)], label="no")
    arrow(ax, [(79, 102.25), (79, 109), (X + 15, 109)])
    rbox(ax, X, 88, 30, 5.5, "Mentor enters marks", fs=8)
    arrow(ax, [(X, 95.5), (X, 90.75)], label="yes", lpos=(X + 3, 93))
    diamond(ax, X, 78, "Mark numeric\nand 0–100?", w=22)
    arrow(ax, [(X, 85.25), (X, 81.5)])
    rbox(ax, 79, 78, 24, 5.5, "Reject input", fs=8, fc="#FDECEA", ec=CRIT)
    arrow(ax, [(X + 11, 78), (67, 78)], label="no")
    arrow(ax, [(79, 80.75), (79, 88), (X + 15, 88)])
    rbox(ax, X, 67, 30, 6.5, "Save, lock marks\n(EVALUATED), notify student", fs=8)
    arrow(ax, [(X, 74.5), (X, 70.25)], label="yes", lpos=(X + 3, 72.5))
    diamond(ax, X, 56, "Mark < 40 or\nattendance < 75%?", w=24, h=8)
    arrow(ax, [(X, 63.75), (X, 60)])
    rbox(ax, 10, 56, 17, 8, "Schedule\nADDITIONAL\nREVIEW", fs=7.6)
    arrow(ax, [(X - 12, 56), (18.5, 56)], label="yes", lpos=(24, 58))
    arrow(ax, [(10, 60), (10, 118), (X - 15, 118)])
    diamond(ax, X, 44, "All checkpoints\nevaluated?", w=22)
    arrow(ax, [(X, 52), (X, 47.5)], label="no", lpos=(X + 3, 50))
    rbox(ax, 79, 44, 22, 5.5, "Next checkpoint", fs=8)
    arrow(ax, [(X + 11, 44), (68, 44)], label="no")
    arrow(ax, [(90, 44), (92, 44), (92, 118), (X + 15, 118)])
    rbox(ax, X, 33, 32, 6.5, "Verify completion certificate\n& attendance ≥ 75%", fs=8)
    arrow(ax, [(X, 40.5), (X, 36.25)], label="yes", lpos=(X + 3, 38.5))
    rbox(ax, X, 22, 30, 5.5, "Mark internship COMPLETED", fs=8)
    arrow(ax, [(X, 29.75), (X, 24.75)])
    rbox(ax, X, 13, 30, 5.5, "Update completion metrics", fs=8)
    arrow(ax, [(X, 19.25), (X, 15.75)])
    node_end(ax, X, 5)
    arrow(ax, [(X, 10.25), (X, 6.8)])
    save(fig, "uml_activity_evaluation.png")


def state_document():
    fig, ax = canvas(10, 3.6, 100, 36)
    node_start(ax, 4, 20)
    S = {"PENDING": (20, 20), "SUBMITTED": (46, 20), "VERIFIED": (78, 28), "REJECTED": (78, 10)}
    for k, (x, y) in S.items():
        rbox(ax, x, y, 15, 6, k, fc=FILL, fs=8.5, bold=True, r=1.6)
    node_end(ax, 96, 28)
    arrow(ax, [(5.4, 20), (12.5, 20)])
    arrow(ax, [(27.5, 20), (38.5, 20)], label="student uploads", lpos=(33, 24.5))
    arrow(ax, [(53.5, 21.5), (70.5, 28)], label="officer verifies", lpos=(60, 27.5))
    arrow(ax, [(53.5, 18.5), (70.5, 10)], label="officer rejects\n[reason given]", lpos=(59, 11.5))
    arrow(ax, [(78, 7), (78, 2.5), (46, 2.5), (46, 17)], label="student resubmits", lpos=(62, 2.5))
    arrow(ax, [(85.5, 28), (94.2, 28)])
    save(fig, "uml_state_document.png")


# ===================================================================== WBS
def wbs():
    fig, ax = canvas(15, 6.6, 150, 66)
    rbox(ax, 75, 60, 46, 6, "1.0  SITES Development Project", fc=ACCENT, ec=ACCENT, color="white", bold=True, fs=10)
    groups = [("1.1 Requirements", ["1.1.1 Stakeholder interviews", "1.1.2 SRS drafting", "1.1.3 SRS review & baseline"]),
              ("1.2 Student Module", ["1.2.1 Profile & registration", "1.2.2 Document upload", "1.2.3 Attendance tracking"]),
              ("1.3 Company Module", ["1.3.1 Company CRUD", "1.3.2 Duplicate detection", "1.3.3 Supervisor accounts"]),
              ("1.4 Evaluation Module", ["1.4.1 Checkpoint scheduling", "1.4.2 Marks entry & validation",
                                         "1.4.3 Additional review flow", "1.4.4 Reminders & escalation"]),
              ("1.5 Report Module", ["1.5.1 Metrics dashboard", "1.5.2 Dept. / company reports", "1.5.3 PDF & Excel export"]),
              ("1.6 Testing", ["1.6.1 Test plan & cases", "1.6.2 Execution & defect fixing", "1.6.3 UAT & sign-off"])]
    w = 23.5
    xs = [2 + w / 2 + i * (w + 1.2) for i in range(6)]
    ax.plot([xs[0], xs[-1]], [52, 52], color=LINE, lw=1.1)
    ax.plot([75, 75], [57, 52], color=LINE, lw=1.1)
    for x, (g, items) in zip(xs, groups):
        ax.plot([x, x], [52, 49], color=LINE, lw=1.1)
        rbox(ax, x, 46, w, 6, g, fc="#DCE7F2", bold=True, fs=8.3)
        yb = 43
        for j, it in enumerate(items):
            y = 37 - j * 8
            ax.plot([x - w / 2 + 1.5, x - w / 2 + 1.5, x - w / 2 + 3], [yb, y, y], color=LINE, lw=1)
            rbox(ax, x + 1.5, y, w - 3, 5.6, it, fc=FILL2, fs=6.9, r=0.6)
    save(fig, "pm_wbs.png")


# ===================================================================== NETWORK (AON)
def network():
    r = critical_path(PROJECT_TASKS)
    fig, ax = canvas(14.6, 6, 146, 60)
    pos = {"Requirements": (30, 30), "Student Module": (56, 46), "Company Module": (56, 14),
           "Evaluation Module": (82, 30), "Report Module": (106, 30), "Testing": (130, 30)}
    pos_short = {"Requirements": "A  Requirements", "Student Module": "B  Student Module",
                 "Company Module": "C  Company Module", "Evaluation Module": "D  Evaluation Module",
                 "Report Module": "E  Report Module", "Testing": "F  Testing"}
    W, H = 20, 15
    for t, (x, y) in pos.items():
        crit = r["slack"][t] == 0
        ec, fc = (CRIT, CRIT_FILL) if crit else (ACCENT, FILL)
        ax.add_patch(Rectangle((x - W / 2, y - H / 2), W, H, fc=fc, ec=ec, lw=1.6 if crit else 1.2, zorder=3))
        for yy in (y + H / 2 - 4, y - H / 2 + 4):
            ax.plot([x - W / 2, x + W / 2], [yy, yy], color=ec, lw=0.9, zorder=4)
        for xx in (x - W / 6, x + W / 6):
            ax.plot([xx, xx], [y + H / 2, y + H / 2 - 4], color=ec, lw=0.9, zorder=4)
            ax.plot([xx, xx], [y - H / 2, y - H / 2 + 4], color=ec, lw=0.9, zorder=4)
        top = (r["es"][t], PROJECT_TASKS[t][0], r["ef"][t])
        bot = (r["ls"][t], r["slack"][t], r["lf"][t])
        for i, v in enumerate(top):
            ax.text(x - W / 3 + i * W / 3, y + H / 2 - 2, str(v), ha="center", va="center", fontsize=8.5, zorder=5)
        for i, v in enumerate(bot):
            ax.text(x - W / 3 + i * W / 3, y - H / 2 + 2, str(v), ha="center", va="center", fontsize=8.5, zorder=5,
                    fontweight="bold" if i == 1 else "normal")
        ax.text(x, y, pos_short[t], ha="center", va="center", fontsize=8, fontweight="bold", zorder=5)
    rbox(ax, 7, 30, 9, 6, "START", fc=INK, ec=INK, color="white", bold=True, fs=8)
    ax.add_patch(Circle((140 - 1, 30), 0.01))
    edges = [("Requirements", "Student Module"), ("Requirements", "Company Module"),
             ("Student Module", "Evaluation Module"), ("Company Module", "Evaluation Module"),
             ("Evaluation Module", "Report Module"), ("Report Module", "Testing")]
    arrow(ax, [(11.5, 30), (30 - W / 2, 30)], color=CRIT, lw=1.8)
    for a, b in edges:
        crit = r["slack"][a] == 0 and r["slack"][b] == 0
        (x1, y1), (x2, y2) = pos[a], pos[b]
        p1 = (x1 + W / 2, y1) if y1 == y2 else (x1 + W / 2 if x1 < x2 - W else x1, y1 + (H / 2 if y2 > y1 else -H / 2))
        if y1 == y2:
            pts = [(x1 + W / 2, y1), (x2 - W / 2, y2)]
        elif y2 != 30:   # fan out from Requirements
            pts = [(x1 + W / 2, y1 + (3 if y2 > y1 else -3)), (x2 - W / 2, y2)]
        else:            # fan in to Evaluation
            pts = [(x1 + W / 2, y1), (x2 - W / 2, y2 + (3 if y1 > y2 else -3))]
        arrow(ax, pts, color=CRIT if crit else ACCENT, lw=1.8 if crit else 1.1)
    # legend
    lx, ly = 2, 55
    ax.add_patch(Rectangle((lx, ly - 9), 22, 10, fc="white", ec=MUTED, lw=0.8))
    ax.text(lx + 11, ly - 0.2, "Node legend", ha="center", va="top", fontsize=7.5, fontweight="bold")
    ax.text(lx + 11, ly - 3.6, "ES | Duration | EF", ha="center", fontsize=7.4)
    ax.text(lx + 11, ly - 5.6, "Task", ha="center", fontsize=7.4, fontweight="bold")
    ax.text(lx + 11, ly - 7.8, "LS | Slack | LF", ha="center", fontsize=7.4)
    ax.text(2, 2, f"Critical path (red): A → B → D → E → F = {r['duration']} days.   "
            f"C (Company Module) has {r['slack']['Company Module']} day of slack.", fontsize=8.5, color=CRIT)
    save(fig, "pm_network.png")


# ===================================================================== GANTT
def gantt():
    r = critical_path(PROJECT_TASKS)
    tasks = list(PROJECT_TASKS)
    fig, ax = plt.subplots(figsize=(11, 4.2))
    for i, t in enumerate(tasks):
        y = len(tasks) - 1 - i
        crit = r["slack"][t] == 0
        ax.barh(y, PROJECT_TASKS[t][0], left=r["es"][t], height=0.5, color=CRIT if crit else ACCENT,
                edgecolor="white", zorder=3)
        ax.text(r["es"][t] + PROJECT_TASKS[t][0] / 2, y, f"{PROJECT_TASKS[t][0]}d", color="white", ha="center",
                va="center", fontsize=8.5, fontweight="bold", zorder=4)
        if r["slack"][t]:
            ax.barh(y, r["slack"][t], left=r["ef"][t], height=0.5, color="white", edgecolor=ACCENT, hatch="////",
                    lw=0.8, zorder=3)
            ax.text(r["lf"][t] + 0.3, y, "1 day slack", va="center", fontsize=8, color=ACCENT)
    ms = [(5, "M1 SRS baselined"), (11, "M2 Student & Company\nmodules done"), (19, "M3 Evaluation\nmodule done"),
          (25, "M4 Reports done"), (30, "M5 Test sign-off\n& go-live")]
    for d, lab in ms:
        ax.axvline(d, color=MUTED, lw=0.7, ls=":", zorder=1)
        ax.scatter([d], [-0.95], marker="D", s=55, color=INK, zorder=5, clip_on=False)
        ax.text(d, -1.35, lab, ha="center", va="top", fontsize=7.4)
    ax.set_yticks(range(len(tasks)))
    ax.set_yticklabels([f"{chr(65 + i)}  {t}" for i, t in enumerate(tasks)][::-1], fontsize=9)
    ax.set_xlim(0, 31)
    ax.set_ylim(-0.95, len(tasks) - 0.4)
    ax.set_xticks(range(0, 31, 1))
    ax.tick_params(axis="x", labelsize=7.5)
    ax.set_xlabel("Project day (working days; week = 5 days)", fontsize=9, labelpad=30)
    ax.grid(axis="x", color="#E3E8EE", lw=0.6, zorder=0)
    for wk in range(0, 31, 5):
        ax.axvline(wk, color="#C9D2DC", lw=0.9, zorder=0)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=CRIT, label="Critical task"), Patch(color=ACCENT, label="Non-critical task"),
                       Patch(fc="white", ec=ACCENT, hatch="////", label="Slack (float)")],
              loc="upper right", fontsize=8, frameon=False)
    ax.set_title("Project schedule: 30 working days", fontsize=10.5, fontweight="bold", loc="left")
    save(fig, "pm_gantt.png")


# ===================================================================== RISK MATRIX
def risk_matrix():
    ranked = rank_risks(PROJECT_RISKS)
    fig, ax = plt.subplots(figsize=(7.5, 5.2))
    P = np.linspace(0, 1, 300)
    I = np.linspace(0, 10, 300)
    PP, II = np.meshgrid(P, I)
    E = PP * II
    from matplotlib.colors import ListedColormap, BoundaryNorm
    cmap = ListedColormap(["#E8F3EA", "#FFF4D6", "#FDE2D0", "#F7C9C4"])
    norm = BoundaryNorm([0, 1.5, 2.5, 3.5, 10], cmap.N)
    ax.contourf(PP, II, E, levels=[0, 1.5, 2.5, 3.5, 10], cmap=cmap, norm=norm)
    for lvl in (1.5, 2.5, 3.5):
        cs = ax.contour(PP, II, E, levels=[lvl], colors=["#9AA5B1"], linewidths=0.7, linestyles=":")
    ax.text(0.95, 9.6, "High (> 3.5)", ha="right", fontsize=8, color=CRIT)
    ax.text(0.95, 3.0, "High-medium (2.5–3.5)", ha="right", fontsize=7.6, color="#9C4A1A")
    ax.text(0.95, 2.0, "Medium (1.5–2.5)", ha="right", fontsize=7.6, color="#8A6D1A")
    ax.text(0.05, 0.4, "Low (< 1.5)", fontsize=8, color="#2F6B3A")
    offsets = {"R1": (10, 8), "R3": (10, -14), "R2": (10, 6), "R4": (-10, -16)}
    for rank, rk in enumerate(ranked, 1):
        ax.scatter(rk["p"], rk["i"], s=120, color=INK, zorder=5)
        ox, oy = offsets[rk["id"]]
        ax.annotate(f"#{rank} {rk['id']} {rk['name']}\nE = {rk['p']} × {rk['i']} = {rk['exposure']}",
                    (rk["p"], rk["i"]), xytext=(ox, oy), textcoords="offset points", fontsize=7.8,
                    ha="left" if ox > 0 else "right", zorder=6,
                    bbox=dict(fc="white", ec="#C9D2DC", pad=2, boxstyle="round,pad=0.3"))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 10)
    ax.set_xlabel("Probability (P)")
    ax.set_ylabel("Impact (I, 1–10)")
    ax.set_title("Risk exposure matrix (E = P × I)", fontsize=10.5, fontweight="bold", loc="left")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    save(fig, "risk_matrix.png")


# ===================================================================== CAPACITY
def capacity():
    c = planned_checkpoints()
    fig, ax = plt.subplots(figsize=(9, 3.6))
    depts = [f"D{i}" for i in range(1, 9)]
    cp1 = np.full(8, 60)
    cp2 = np.full(8, 60)
    add = np.full(8, 6)
    ax.bar(depts, cp1, color=ACCENT, label="Checkpoint 1 (60)", zorder=3)
    ax.bar(depts, cp2, bottom=cp1, color="#7FA7CC", label="Checkpoint 2 (60)", zorder=3)
    ax.bar(depts, add, bottom=cp1 + cp2, color=CRIT, label="Additional review, 10% (6)", zorder=3)
    for i in range(8):
        ax.text(i, 128.5, "126", ha="center", fontsize=8.5, fontweight="bold")
    ax.set_ylim(0, 145)
    ax.set_ylabel("Evaluation checkpoints")
    ax.grid(axis="y", color="#E3E8EE", zorder=0)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(fontsize=8, frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    ax.set_title(f"Planned checkpoints per department: 8 × 126 = {c['total']}", fontsize=10.5,
                 fontweight="bold", loc="left")
    save(fig, "capacity_departments.png")


if __name__ == "__main__":
    usecase()
    class_diagram()
    sequences()
    activity_registration()
    activity_evaluation()
    state_document()
    wbs()
    network()
    gantt()
    risk_matrix()
    capacity()
