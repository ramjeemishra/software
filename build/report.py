"""Builds the Case Study 155 project report (all six deliverables) as a Word document."""
import os
import subprocess
import sys
from datetime import date

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Cm, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
DIAG = os.path.join(ROOT, "diagrams")
PROTO = os.path.join(ROOT, "prototype")
OUT = os.path.join(ROOT, "Case Study 155 - SITES Project Report.docx")
sys.path.insert(0, PROTO)
from ims_core import critical_path, PROJECT_TASKS, rank_risks, PROJECT_RISKS, planned_checkpoints  # noqa

NAVY = RGBColor(0x1F, 0x3A, 0x5F)
GREY = RGBColor(0x55, 0x60, 0x6B)
HEAD_FILL = "1F3A5F"
ALT_FILL = "F2F5F9"

# ------------------------------------------------------------------ run the tests for evidence
proc = subprocess.run([sys.executable, "-m", "unittest", "test_ims", "-v"], cwd=PROTO,
                      capture_output=True, text=True)
TEST_LOG = proc.stderr.strip()
TEST_LINES = [l for l in TEST_LOG.splitlines() if l.startswith("test_TC")]
TEST_STATUS = {}
for l in TEST_LINES:
    tc = "TC-" + l.split("_")[1][2:]
    TEST_STATUS[tc] = "Pass" if l.rstrip().endswith("ok") else "Fail"
RUN_DATE = date.today().strftime("%d %b %Y")
N_PASS = sum(1 for v in TEST_STATUS.values() if v == "Pass")
N_TOTAL = len(TEST_STATUS)
with open(os.path.join(PROTO, "test_results.txt"), "w") as f:
    f.write(f"Run date: {RUN_DATE}\nPython {sys.version.split()[0]}\n\n{TEST_LOG}\n")

CPM = critical_path(PROJECT_TASKS)
CAP = planned_checkpoints()
RISKS = rank_risks(PROJECT_RISKS)

# ------------------------------------------------------------------ document setup
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
for side in ("left_margin", "right_margin"):
    setattr(sec, side, Cm(2.3))
sec.top_margin, sec.bottom_margin = Cm(2.2), Cm(2.2)

styles = doc.styles
normal = styles["Normal"]
normal.font.name = "Calibri"
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
normal.font.size = Pt(11)
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.12
for lvl, size, before in ((1, 17, 18), (2, 13.5, 14), (3, 11.5, 10)):
    st = styles[f"Heading {lvl}"]
    st.font.name = "Calibri"
    st.element.rPr.rFonts.set(qn("w:asciiTheme"), "") if False else None
    rpr = st.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(a), "Calibri")
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rfonts.get(qn(a)) is not None:
            del rfonts.attrib[qn(a)]
    st.font.size = Pt(size)
    st.font.bold = True
    st.font.color.rgb = NAVY
    st.paragraph_format.space_before = Pt(before)
    st.paragraph_format.space_after = Pt(6)
    st.paragraph_format.keep_with_next = True
cap_style = styles["Caption"]
cap_style.font.name = "Calibri"
cap_style.font.size = Pt(9)
cap_style.font.italic = True
cap_style.font.color.rgb = GREY


def field(par, instr):
    r = par.add_run()
    b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin")
    t = OxmlElement("w:instrText"); t.set(qn("xml:space"), "preserve"); t.text = instr
    s = OxmlElement("w:fldChar"); s.set(qn("w:fldCharType"), "separate")
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end")
    r._r.append(b); r._r.append(t); r._r.append(s)
    r2 = par.add_run("1"); r2._r.append(e)


# header / footer
hp = sec.header.paragraphs[0]
hp.text = "Case Study 155  |  Student Internship Tracking and Evaluation System"
hp.runs[0].font.size = Pt(8.5); hp.runs[0].font.color.rgb = GREY
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run("Page "); r.font.size = Pt(8.5); r.font.color.rgb = GREY
field(fp, "PAGE")
sec.different_first_page_header_footer = True


def H(text, lvl=1):
    return doc.add_heading(text, level=lvl)


def P(text="", bold_lead=None, italic=False, size=None, color=None, align=None, after=None):
    p = doc.add_paragraph()
    if bold_lead:
        rr = p.add_run(bold_lead); rr.bold = True
        if size: rr.font.size = Pt(size)
    rr = p.add_run(text)
    rr.italic = italic
    if size: rr.font.size = Pt(size)
    if color: rr.font.color.rgb = color
    if align: p.alignment = align
    if after is not None: p.paragraph_format.space_after = Pt(after)
    return p


def B(items, style="List Bullet"):
    for it in items:
        p = doc.add_paragraph(style=style)
        p.paragraph_format.space_after = Pt(3)
        if isinstance(it, tuple):
            rr = p.add_run(it[0]); rr.bold = True
            p.add_run(it[1])
        else:
            p.add_run(it)


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def T(header, rows, widths, size=9, bold_first=False, highlight=None):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        rr = c.paragraphs[0].add_run(h); rr.bold = True; rr.font.size = Pt(size); rr.font.color.rgb = RGBColor(255, 255, 255)
        shade(c, HEAD_FILL)
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            par = cells[i].paragraphs[0]
            rr = par.add_run(str(v)); rr.font.size = Pt(size)
            if bold_first and i == 0: rr.bold = True
            if highlight and highlight(row):
                shade(cells[i], "FBECEA")
            elif ri % 2 == 1:
                shade(cells[i], ALT_FILL)
    for row in t.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Cm(w)
        for c in row.cells:
            for par in c.paragraphs:
                par.paragraph_format.space_after = Pt(1)
                par.paragraph_format.line_spacing = 1.0
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


FIG = [0]


def IMG(name, width_cm, caption):
    FIG[0] += 1
    doc.add_picture(os.path.join(DIAG, name), width=Cm(width_cm))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.paragraphs[-1].paragraph_format.keep_with_next = True
    c = doc.add_paragraph(f"Figure {FIG[0]}: {caption}", style="Caption")
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER


def pagebreak():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ================================================================== COVER
for _ in range(5):
    doc.add_paragraph()
P("Software Engineering & Project Management", size=13, color=GREY, align=WD_ALIGN_PARAGRAPH.CENTER)
P("Case Study No. 155", size=13, color=GREY, align=WD_ALIGN_PARAGRAPH.CENTER, after=18)
p = P("Student Internship Tracking and Evaluation System (SITES)", size=26, color=NAVY,
      align=WD_ALIGN_PARAGRAPH.CENTER, after=10)
p.runs[0].bold = True
P("Complete Project Report: SRS, UML Package, Project Plan, Capacity Analysis, Test Plan & Evidence, "
  "Risk Register & Closure Note", size=12, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=60)
for lab in ("Student name", "Roll number", "Course", "Semester", "Submission date"):
    val = {"Course": "B.Tech CSE 2025–29", "Semester": "III"}.get(lab, "____________________________")
    P(val, bold_lead=f"{lab}:  ", align=WD_ALIGN_PARAGRAPH.CENTER, after=4)
pagebreak()

# ================================================================== CONTENTS
H("Contents", 1)
p = doc.add_paragraph()
field(p, 'TOC \\o "1-2" \\h \\z \\u')
pagebreak()

# ================================================================== 0. EXECUTIVE SUMMARY & JUSTIFICATION
H("1. Executive Summary", 1)
P("The college currently tracks every student internship (company details, duration, mentor, attendance and "
  "evaluation marks) in spreadsheets. With 8 departments and 60 students per department, that is 480 internships, "
  f"{CAP['total']:,} planned evaluation checkpoints and roughly 1,440 mandatory documents in one cycle. "
  "Spreadsheets cannot show at a glance who is still waiting for an evaluation, whose documents are missing, or "
  "whether a mark was changed after it was entered.")
P("This report specifies, designs, plans and tests a centralised web-based Student Internship Tracking and "
  "Evaluation System (SITES). Its headline results are:")
B([("Capacity: ", f"{CAP['base']} regular + {CAP['additional']} additional-review checkpoints = {CAP['total']:,} "
                  "planned evaluation checkpoints per cycle (126 per department)."),
   ("Schedule: ", f"{CPM['duration']} working days. Critical path: Requirements → Student Module → Evaluation Module "
                  "→ Report Module → Testing. The Company Module has 1 day of slack."),
   ("Risk: ", "Missing internship documents and delayed mentor feedback share the highest exposure (3.0). Missing "
              "documents ranks first because its impact is higher (6 vs 5)."),
   ("Quality: ", f"{N_TOTAL} automated test cases were written against a working prototype of the business rules; "
                 f"{N_PASS} of {N_TOTAL} passed on {RUN_DATE}.")])

H("1.1 Justification for a Centralised System", 2)
P("The brief asks for the proposal to be justified. The table below links each weakness of the current spreadsheet "
  "process to the system feature that removes it.")
T(["Problem with spreadsheets today", "Consequence", "How SITES solves it"],
  [["Several copies of the sheet held by staff, mentors and departments", "No single source of truth; version conflicts",
    "One central database; every user sees the same live record"],
   ["No validation on cells", "Marks such as 110 or −5, end date before start date",
    "Field validation (marks 0–100, duration 28–168 days)"],
   ["No status for documents", "Missing offer letters or NOCs discovered late",
    "Document workflow: Pending → Submitted → Verified / Rejected"],
   ["Pending evaluations found by manual scanning", "Mentor delays go unnoticed until results are due",
    "Automatic reminders, overdue flags and an evaluation-pending dashboard"],
   ["Free-text company names", "Duplicate companies (\"Infotech Pvt Ltd\" vs \"INFOTECH PRIVATE LIMITED\")",
    "Duplicate check on GSTIN or normalised name + city"],
   ["Anyone with the file can edit any mark", "Incorrect or tampered marks cannot be traced",
    "Role-based access, mark locking, approved corrections with an audit log"],
   ["Sheets shared over e-mail", "Student personal data exposed", "Login, HTTPS, least-privilege access"],
   ["Reports built by hand", "Hours of copy-paste each term", "One-click PDF / Excel reports and live metrics"]],
  [5.0, 5.2, 6.2])
P("Three options were compared before recommending a custom system:")
T(["Option", "Cost", "Fit to college rules", "Effort / risk", "Verdict"],
  [["A. Keep spreadsheets, add a shared drive", "Lowest", "Poor: no validation, workflow or reminders",
    "Low effort, but every current problem remains", "Rejected"],
   ["B. Buy a commercial placement / ERP module", "High licence cost per year",
    "Partial: generic workflow, local rules need customisation", "Vendor lock-in; slow to change",
    "Not preferred"],
   ["C. Build SITES (custom web application)", "Moderate, one-time (30-day project)",
    "Full: rules for duration, checkpoints and reviews built in", "Controlled by the college; extensible",
    "Recommended"]],
  [4.2, 2.7, 3.9, 3.6, 2.0], highlight=lambda r: r[-1] == "Recommended")
P("Option C is recommended. It is the only option that enforces the college's own evaluation rules. It fits a "
  "30-working-day schedule, and the college owns the data and the code.")

H("1.2 Assumptions Used Throughout", 2)
P("The brief leaves some rules open. The assumptions below are used consistently in every deliverable and should "
  "be confirmed with the placement cell. Each is easy to change, because it lives in one place in the design.")
T(["ID", "Assumption", "Where it is used"],
  [["A1", "Internship duration must be between 28 days (4 weeks) and 168 days (24 weeks).", "BR-01, FR-03, TC-01 to TC-05"],
   ["A2", "Each \"additional review\" adds exactly one extra checkpoint for that student.", "Capacity analysis, FR-14"],
   ["A3", "A review is triggered by a checkpoint mark below 40/100 or attendance below 75%.", "BR-04, FR-14, TC-19, TC-20"],
   ["A4", "Marks are recorded out of 100 per checkpoint.", "BR-02, FR-12"],
   ["A5", "An evaluation is overdue 7 days after its due date.", "BR-07, FR-15, TC-21"],
   ["A6", "Risk exposure ties are broken by the higher impact.", "Risk register"],
   ["A7", "Project calendar: 5 working days per week; illustrative start Monday 4 January 2027.", "Project plan"]],
  [1.2, 10.0, 5.2])
pagebreak()

# ================================================================== 2. SRS
H("2. Deliverable 1: Software Requirements Specification (SRS)", 1)
H("2.1 Purpose and Scope", 2)
P("This SRS follows the structure of IEEE 830. It defines what SITES must do. SITES manages the full internship "
  "lifecycle: registration, document verification, mentor assignment, attendance, checkpoint evaluations, "
  "additional reviews, completion and reporting. It covers 8 departments, 480 students per cycle and "
  "all five user roles. Out of scope: payroll or stipend payment, company recruitment, and any integration with "
  "the university ERP beyond CSV import and export.")
H("2.2 Definitions", 2)
T(["Term", "Meaning"],
  [["Checkpoint", "A scheduled evaluation of an internship (mid-term and final). Each produces one mark out of 100."],
   ["Additional review", "An extra checkpoint created when a student scores below 40 or attendance falls below 75%."],
   ["NOC", "No-Objection Certificate issued by the college for the internship."],
   ["PO", "Placement Officer: placement-cell staff who verify documents and monitor progress."],
   ["Exposure", "Risk probability × impact."],
   ["SITES", "Student Internship Tracking and Evaluation System (this product)."]],
  [3.5, 12.9])

H("2.3 Requirements Elicitation", 2)
P("The objective names four stakeholder groups. The table lists the elicitation technique planned for each "
  "group and the needs it is expected to surface. These needs are the sources cited in the requirement tables.")
T(["Stakeholder", "Technique", "Key needs captured"],
  [["Students", "Questionnaire (sample of 60, across departments) + focus group",
    "Register online, upload documents once, see status and marks without e-mailing staff"],
   ["Placement staff", "Structured interviews; observation of current spreadsheet process",
    "Verify documents quickly, find pending evaluations, avoid duplicate companies, generate reports"],
   ["Faculty mentors", "Interviews + walkthrough of current marks sheet",
    "Single list of mentees, quick mark entry, reminders, protection from accidental edits"],
   ["Companies (supervisors)", "Short e-mail survey + phone interviews",
    "Simple attendance and feedback form; no need for training"]],
  [3.4, 5.6, 7.4])

H("2.4 Overall Description", 2)
P("SITES is a new, stand-alone web application used through a browser on desktop and mobile. It has four "
  "functional modules (Student, Company, Evaluation, Report) on a shared database, plus a notification service.", )
T(["User class", "Description", "Main privileges"],
  [["Student", "480 per cycle; occasional use", "Register internship, upload documents, view own progress"],
   ["Faculty Mentor", "Assigned to students in own department", "View mentees, enter checkpoint marks"],
   ["Placement Officer", "Central placement-cell staff", "Verify documents, manage companies, assign mentors, reports, approve mark corrections"],
   ["Company Supervisor", "External; limited access", "Submit weekly attendance and feedback for own interns"],
   ["Administrator", "IT / system owner", "Manage users, departments, batches, configuration"]],
  [3.4, 5.6, 7.4])
P("Constraints: must run on the college's existing Linux server or a cloud host; must comply with India's Digital "
  "Personal Data Protection Act, 2023 for student data; must be built in 30 working days.",
  bold_lead="Constraints and dependencies. ")

H("2.5 Functional Requirements", 2)
P("Priority uses MoSCoW (M = Must, S = Should). Each requirement is traced to a use case in Section 3 and a test case in Section 6.")
FR = [
    ("FR-01", "Users log in and see only the functions of their role (Student, Mentor, PO, Supervisor, Admin).", "M", "All", "UC13"),
    ("FR-02", "A student registers an internship: company, role, mentor preference, start and end dates, location.", "M", "Students", "UC01"),
    ("FR-03", "The system rejects an end date not after the start date and any duration outside 28–168 days.", "M", "Placement staff", "UC01"),
    ("FR-04", "A student uploads the offer letter, NOC and completion certificate (PDF/JPG/PNG, ≤ 5 MB).", "M", "Students, PO", "UC02"),
    ("FR-05", "The PO verifies or rejects each document; a rejection requires a reason; status history is kept.", "M", "Placement staff", "UC07"),
    ("FR-06", "An internship becomes ACTIVE only after the offer letter and NOC are verified.", "M", "Placement staff", "UC07"),
    ("FR-07", "The PO creates and edits company records (name, city, GSTIN, contact).", "M", "Placement staff", "UC08"),
    ("FR-08", "The system blocks a duplicate company with the same GSTIN, or the same normalised name and city.", "M", "Placement staff", "UC09"),
    ("FR-09", "The PO assigns a faculty mentor; the system warns when a mentor exceeds the configured load.", "M", "Placement staff", "UC10"),
    ("FR-10", "The company supervisor submits weekly attendance and qualitative feedback.", "M", "Companies", "UC06"),
    ("FR-11", "On activation the system creates two checkpoints (mid-term, final) with due dates.", "M", "Mentors, PO", "UC04"),
    ("FR-12", "Only the assigned mentor can enter a checkpoint mark; marks must be numeric, 0–100, ≤ 2 decimals.", "M", "Mentors", "UC04"),
    ("FR-13", "A submitted mark is locked; a correction needs PO approval and a written reason, and is audited.", "M", "Placement staff", "UC04"),
    ("FR-14", "A mark below 40 or attendance below 75% automatically schedules one additional review checkpoint.", "M", "Mentors", "UC05"),
    ("FR-15", "Reminders are sent on the due date; checkpoints pending more than 7 days are flagged overdue and escalated.", "S", "Placement staff", "UC12"),
    ("FR-16", "A student views registration status, document status, marks and feedback.", "M", "Students", "UC03"),
    ("FR-17", "A dashboard shows completion rate, evaluation-pending rate, overdue count and document backlog by department.", "M", "Placement staff", "UC11"),
    ("FR-18", "Reports by department, company or batch can be exported to PDF and Excel.", "S", "Placement staff", "UC11"),
    ("FR-19", "The administrator manages users, departments and academic batches.", "M", "Admin", "UC13"),
    ("FR-20", "Existing spreadsheet data can be imported from CSV with a validation report of rejected rows.", "S", "Placement staff", "UC08"),
    ("FR-21", "An internship is COMPLETED only when all checkpoints are evaluated, the certificate is verified and attendance ≥ 75%.", "M", "Placement staff", "UC07"),
]
T(["ID", "Requirement", "Pri.", "Source", "UC"], [list(f) for f in FR], [1.4, 9.8, 1.0, 2.6, 1.6], size=8.5, bold_first=True)

H("2.6 Business Rules", 2)
T(["ID", "Rule"],
  [["BR-01", "Internship duration: end > start and 28 ≤ days ≤ 168."],
   ["BR-02", "Marks: numeric, 0–100, at most 2 decimals; entered only by the assigned mentor; locked on submission."],
   ["BR-03", "Document states: PENDING → SUBMITTED → VERIFIED or REJECTED; REJECTED → SUBMITTED on resubmission. "
             "Only a student submits; only a PO verifies or rejects."],
   ["BR-04", "Additional review when a checkpoint mark < 40 or attendance < 75%."],
   ["BR-05", "Companies are duplicates if GSTIN matches, or normalised name (ignoring case, punctuation, \"Pvt\", \"Ltd\", etc.) and city match."],
   ["BR-06", "Completion requires all checkpoints EVALUATED, completion certificate VERIFIED and attendance ≥ 75%."],
   ["BR-07", "A checkpoint is overdue when it is still PENDING more than 7 days after its due date."],
   ["BR-08", "Every mark correction stores who approved it, when, the old and new value and the reason."]],
  [1.6, 14.8], size=9, bold_first=True)

H("2.7 Non-Functional Requirements", 2)
T(["ID", "Category", "Requirement (measurable)"],
  [["NFR-01", "Performance", "95% of pages load in ≤ 3 s with 200 concurrent users (the peak at checkpoint deadlines)."],
   ["NFR-02", "Capacity / scalability", f"Handle ≥ {CAP['total']:,} checkpoints and 480 internships per cycle with 3× headroom (≥ 3,000 checkpoints)."],
   ["NFR-03", "Availability", "99% uptime, 8 am–8 pm on working days; maintenance only outside evaluation windows."],
   ["NFR-04", "Security", "Role-based access control; passwords hashed with bcrypt; HTTPS (TLS 1.2+); 30-minute idle session timeout."],
   ["NFR-05", "Privacy", "Students see only their own records; personal data processed per the DPDP Act, 2023."],
   ["NFR-06", "Auditability", "All mark changes and document status changes logged with user, time, old and new values; logs are read-only."],
   ["NFR-07", "Reliability", "Daily automated backup; recovery point objective 24 h; recovery time objective 4 h."],
   ["NFR-08", "Usability", "A first-time mentor can submit a checkpoint mark in under 5 minutes without training; layout works on mobile."],
   ["NFR-09", "Accessibility", "Conforms to WCAG 2.1 level AA."],
   ["NFR-10", "Maintainability", "Modules separated (Student, Company, Evaluation, Report); ≥ 70% automated test coverage of business rules."],
   ["NFR-11", "Compatibility", "Latest two versions of Chrome, Edge, Firefox and Safari."],
   ["NFR-12", "Data integrity", "Uploads limited to PDF/JPG/PNG ≤ 5 MB and virus-scanned before storage."]],
  [1.6, 3.2, 11.6], size=8.8, bold_first=True)

H("2.8 Requirements Traceability Matrix", 2)
P("Each functional requirement is traced forward to the use case that realises it, the design classes that "
  "implement it and the test cases that verify it. Requirements with an \"ST\" test are covered by planned "
  "manual system or user-acceptance tests (Section 6.4).")
RTM = [
    ("FR-01", "UC13", "User + subclasses", "ST-01"),
    ("FR-02", "UC01", "Internship, Student", "TC-01, TC-03"),
    ("FR-03", "UC01", "Internship", "TC-01 – TC-05"),
    ("FR-04", "UC02", "Document", "TC-14"),
    ("FR-05", "UC07", "Document, PlacementOfficer", "TC-14, TC-15, TC-16"),
    ("FR-06", "UC07", "Internship, Document", "TC-17, TC-18"),
    ("FR-07", "UC08", "Company", "ST-02"),
    ("FR-08", "UC09", "Company", "TC-24, TC-25, TC-26"),
    ("FR-09", "UC10", "FacultyMentor, Internship", "ST-03"),
    ("FR-10", "UC06", "AttendanceRecord, CompanySupervisor", "ST-04"),
    ("FR-11", "UC04", "EvaluationCheckpoint", "TC-22, ST-05"),
    ("FR-12", "UC04", "EvaluationCheckpoint", "TC-06 – TC-11"),
    ("FR-13", "UC04", "EvaluationCheckpoint", "TC-12, TC-13"),
    ("FR-14", "UC05", "EvaluationCheckpoint", "TC-19, TC-20"),
    ("FR-15", "UC12", "EvaluationCheckpoint, Notification", "TC-21"),
    ("FR-16", "UC03", "Student, Internship", "ST-06"),
    ("FR-17", "UC11", "Internship, EvaluationCheckpoint", "TC-30"),
    ("FR-18", "UC11", "PlacementOfficer (report service)", "ST-07"),
    ("FR-19", "UC13", "User, Department", "ST-01"),
    ("FR-20", "UC08", "Company, Internship", "ST-08"),
    ("FR-21", "UC07", "Internship", "TC-22, TC-23"),
]
T(["Requirement", "Use case", "Design class(es)", "Test case(s)"], [list(r) for r in RTM], [2.4, 2.0, 6.6, 5.4],
  size=8.8, bold_first=True)
P("Coverage: 21 of 21 functional requirements are traced to a use case, a design class and at least one test. "
  "13 are verified by automated tests; 8 by planned system or UAT tests.", italic=True)
pagebreak()

# ================================================================== 3. UML
H("3. Deliverable 2: UML Package", 1)
P("The package models internship registration and evaluation, as the objective requires. All diagrams use the same "
  "names: the 13 use cases, the class names and the status values (REGISTERED, ACTIVE, COMPLETED; PENDING, "
  "SUBMITTED, VERIFIED, REJECTED; EVALUATED) are identical in every view.")
H("3.1 Use Case Diagram", 2)
IMG("uml_usecase.png", 15.5, "Use case diagram: five actors and thirteen use cases")
P("Two use cases are described in detail below. They are the core of the registration and evaluation workflows.")
T(["UC01 Register Internship", ""],
  [["Actor", "Student (primary); Placement Officer (secondary)"],
   ["Precondition", "Student is logged in and has no active internship for the cycle."],
   ["Main flow", "1. Student enters company, role, dates. 2. System validates duration (BR-01). 3. System finds or "
                 "creates the company, applying the duplicate check (UC09). 4. System saves the internship as "
                 "REGISTERED and shows the document checklist. 5. Student uploads offer letter and NOC (UC02). "
                 "6. PO verifies documents (UC07). 7. System sets the internship to ACTIVE and creates two checkpoints."],
   ["Alternate flows", "2a. Duration invalid → error shown, student corrects dates. 6a. Document rejected → reason "
                       "shown; student resubmits."],
   ["Postcondition", "Internship ACTIVE, mentor assigned, checkpoints scheduled."]],
  [3.2, 13.2], size=9, bold_first=True)
T(["UC04 Submit Checkpoint Evaluation", ""],
  [["Actor", "Faculty Mentor (primary)"],
   ["Precondition", "Internship ACTIVE; checkpoint PENDING; mentor is the assigned mentor."],
   ["Main flow", "1. Mentor opens the pending list. 2. Mentor enters mark and remarks. 3. System validates the mark "
                 "(BR-02). 4. System saves, locks and sets the checkpoint to EVALUATED. 5. System checks BR-04. "
                 "6. Student is notified."],
   ["Alternate flows", "3a. Invalid mark → rejected. 5a. Mark < 40 or attendance < 75% → UC05 creates an additional "
                       "review checkpoint. 7a. Mentor needs to change a locked mark → correction request approved by PO (BR-08)."],
   ["Postcondition", "Mark stored and locked; metrics updated."]],
  [3.2, 13.2], size=9, bold_first=True)
H("3.2 Class Diagram", 2)
IMG("uml_class.png", 16.4, "Class diagram: domain model of SITES")
P("User is abstract, with four concrete roles. Internship is the central class. It is owned by one Student, hosted by "
  "one Company and mentored by one FacultyMentor, and it is composed of its Documents, AttendanceRecords and "
  "EvaluationCheckpoints (these cannot exist without the internship). The multiplicity 2..3 on checkpoints captures "
  "two regular checkpoints plus at most one additional review (assumption A2).")
H("3.3 Sequence Diagrams", 2)
IMG("uml_sequence_registration.png", 15.5, "Sequence diagram SD-1: internship registration and document verification")
IMG("uml_sequence_evaluation.png", 15.5, "Sequence diagram SD-2: checkpoint evaluation")
H("3.4 Activity Diagrams", 2)
IMG("uml_activity_registration.png", 11.5, "Activity diagram AD-1: internship registration workflow")
IMG("uml_activity_evaluation.png", 12.0, "Activity diagram AD-2: evaluation workflow with additional review")
H("3.5 State Diagram (supporting)", 2)
IMG("uml_state_document.png", 15.0, "State machine of a Document, the basis of the document-status tests")
H("3.6 Package Consistency Check", 2)
T(["Workflow / concept", "Use case", "Class", "Sequence", "Activity / State"],
  [["Internship registration", "UC01, UC09", "Internship, Company", "SD-1 msgs 1–11", "AD-1"],
   ["Document verification", "UC02, UC07", "Document", "SD-1 msgs 12–18", "AD-1, state diagram"],
   ["Checkpoint evaluation", "UC04", "EvaluationCheckpoint", "SD-2 msgs 1–16", "AD-2"],
   ["Additional review", "UC05 «extend» UC04", "EvaluationCheckpoint.kind", "SD-2 opt frame", "AD-2 left loop"],
   ["Reminders / escalation", "UC12", "Notification", "SD-2 msg 1, 14–15", "AD-2 overdue branch"]],
  [3.6, 2.9, 3.6, 3.1, 3.2], size=8.8, bold_first=True)
pagebreak()

# ================================================================== 4. PROJECT PLAN
H("4. Deliverable 3: Project Plan", 1)
H("4.1 Work Breakdown Structure", 2)
IMG("pm_wbs.png", 16.4, "Work breakdown structure (three levels)")
H("4.2 Activities, Durations and Dependencies", 2)
T(["ID", "Activity", "Duration (days)", "Predecessor(s)"],
  [["A", "Requirements", 5, "–"], ["B", "Student Module", 6, "A"], ["C", "Company Module", 5, "A"],
   ["D", "Evaluation Module", 8, "B, C"], ["E", "Report Module", 6, "D"], ["F", "Testing", 5, "E"]],
  [1.4, 6.0, 3.5, 5.5], bold_first=True)
H("4.3 Critical Path Calculation", 2)
P("Forward pass: ES = latest EF of the predecessors; EF = ES + duration. Backward pass: LF = earliest LS of the "
  "successors; LS = LF − duration. Slack = LS − ES.")
order = list(PROJECT_TASKS)
T(["Activity", "Dur.", "ES", "EF", "LS", "LF", "Slack", "Critical?"],
  [[f"{chr(65 + i)}  {t}", PROJECT_TASKS[t][0], CPM["es"][t], CPM["ef"][t], CPM["ls"][t], CPM["lf"][t],
    CPM["slack"][t], "Yes" if CPM["slack"][t] == 0 else "No"] for i, t in enumerate(order)],
  [4.6, 1.4, 1.4, 1.4, 1.4, 1.4, 1.6, 2.6], highlight=lambda r: r[-1] == "No")
P("Path A–B–D–E–F = 5 + 6 + 8 + 6 + 5 = 30 days.  Path A–C–D–E–F = 5 + 5 + 8 + 6 + 5 = 29 days.",
  bold_lead="Paths: ")
P(f"Project duration = {CPM['duration']} working days (6 weeks). Critical path: Requirements → Student Module → "
  "Evaluation Module → Report Module → Testing. Only the Company Module has slack, and only 1 day of it. Any delay "
  "on the other five activities delays the whole project day for day.", bold_lead="Result: ")
IMG("pm_network.png", 16.4, "Activity-on-node network diagram with forward and backward pass values")
H("4.4 Gantt Chart and Milestones", 2)
IMG("pm_gantt.png", 16.4, "Gantt chart with critical tasks, slack and milestones")
T(["Activity", "Working days", "Start (illustrative)", "Finish (illustrative)"],
  [["A Requirements", "1–5", "Mon 04 Jan 2027", "Fri 08 Jan 2027"],
   ["B Student Module", "6–11", "Mon 11 Jan 2027", "Mon 18 Jan 2027"],
   ["C Company Module", "6–10 (+1 slack)", "Mon 11 Jan 2027", "Fri 15 Jan 2027"],
   ["D Evaluation Module", "12–19", "Tue 19 Jan 2027", "Thu 28 Jan 2027"],
   ["E Report Module", "20–25", "Fri 29 Jan 2027", "Fri 05 Feb 2027"],
   ["F Testing", "26–30", "Mon 08 Feb 2027", "Fri 12 Feb 2027"]],
  [4.4, 3.4, 4.3, 4.3], size=9, bold_first=True)
T(["Milestone", "Day", "Exit criterion"],
  [["M1 SRS baselined", "5", "SRS reviewed and signed off by placement cell"],
   ["M2 Student & Company modules done", "11", "Registration, upload, company CRUD and duplicate check pass unit tests"],
   ["M3 Evaluation module done", "19", "Checkpoint, marks, locking and additional-review rules pass unit tests"],
   ["M4 Reports done", "25", "Dashboard metrics and exports reviewed with the PO"],
   ["M5 Test sign-off & go-live", "30", "All Must test cases pass; no open Critical/High defects; UAT signed"]],
  [5.2, 1.4, 9.8], size=9, bold_first=True)
H("4.5 Schedule Control", 2)
B(["Track progress daily against the critical path; a 1-day slip on B, D, E or F moves go-live by 1 day.",
   "The Evaluation Module (8 days) is the longest critical task. Its detailed design starts during the Student "
   "Module, so coding can begin on day 12 without waiting for design work.",
   "If the Company Module slips by more than 1 day it becomes critical. Its progress is checked on day 9.",
   "Schedule Performance Index (earned value ÷ planned value) is reported at each milestone; below 0.9 triggers "
   "corrective action (overtime, scope deferral of Should requirements FR-15, FR-18, FR-20)."])
pagebreak()

# ================================================================== 5. CAPACITY
H("5. Deliverable 4: Capacity Analysis", 1)
H("5.1 Evaluation Checkpoint Calculation", 2)
T(["Step", "Calculation", "Result"],
  [["1. Total students", "8 departments × 60 students", f"{CAP['students']}"],
   ["2. Regular checkpoints", f"{CAP['students']} students × 2 checkpoints", f"{CAP['base']}"],
   ["3. Students needing additional review", f"10% × {CAP['students']}", f"{CAP['additional']}"],
   ["4. Additional checkpoints", f"{CAP['additional']} students × 1 extra checkpoint (A2)", f"{CAP['additional']}"],
   ["5. Total planned checkpoints", f"{CAP['base']} + {CAP['additional']}", f"{CAP['total']:,}"]],
  [5.6, 7.6, 3.2], bold_first=True, highlight=lambda r: r[0].startswith("5."))
P(f"Total planned evaluation checkpoints = {CAP['total']:,} per internship cycle. The same figure is checked by "
  "automated test TC-27.", bold_lead="Answer: ")
IMG("capacity_departments.png", 15.5, "Checkpoints per department (60 + 60 + 6 = 126)")
H("5.2 Breakdown by Evaluation Window", 2)
T(["Window", "Checkpoints", "Share"],
  [["Checkpoint 1 (mid-term)", "480", "47.6%"], ["Checkpoint 2 (final)", "480", "47.6%"],
   ["Additional reviews", "48", "4.8%"], ["Total", "1,008", "100%"]],
  [7.0, 4.5, 4.9], bold_first=True)
H("5.3 Sensitivity Analysis", 2)
P("The 10% review rate is an estimate. The table shows how the total changes if the actual rate differs. It also "
  "shows the alternative reading of the brief, in which a review repeats both checkpoints.")
T(["Review rate", "Students reviewed", "Extra checkpoints (1 each)", "Total (1 each)", "Total if review = 2 checkpoints"],
  [[f"{int(r * 100)}%", int(480 * r), int(480 * r), 960 + int(480 * r), 960 + 2 * int(480 * r)]
   for r in (0, 0.05, 0.10, 0.15, 0.20)],
  [2.6, 3.2, 3.8, 2.8, 4.0], highlight=lambda r: r[0] == "10%")
H("5.4 Workload Implications", 2)
P("Assumption for planning only: one faculty mentor per 15 students, i.e. 4 mentors per department and 32 in total, "
  "and about 30 minutes per evaluation.")
B([f"Checkpoints per mentor per cycle = {CAP['total']:,} ÷ 32 ≈ 31.5.",
   "Per regular window each mentor evaluates 15 students, about 7.5 hours of work.",
   "Peak load: 480 evaluations fall due in each regular window. If a window is 5 working days, that is about 96 "
   "evaluations per day across the college, and up to 200 concurrent users at the deadline (basis for NFR-01).",
   "System sizing (NFR-02) uses 3× headroom: ≥ 3,000 checkpoints and ≈ 4,500 documents per cycle."])
pagebreak()

# ================================================================== 6. TEST PLAN
H("6. Deliverable 5: Test Plan & Evidence", 1)
H("6.1 Scope and Strategy", 2)
P("Testing concentrates on the three areas named in the objectives: document status, evaluation marks and "
  "internship duration rules. It also covers the evaluation workflow end to end and the duplicate-company rule.")
T(["Level", "What is tested", "Technique", "Who"],
  [["Unit", "Business rules (BR-01 to BR-08)", "Boundary value analysis, equivalence partitioning", "Developers (automated)"],
   ["Integration", "Internship ↔ Document ↔ Checkpoint workflow", "State-transition testing", "Developers (automated)"],
   ["System", "End-to-end flows through the web UI, performance, security", "Scenario-based, load test (200 users)", "QA"],
   ["Acceptance (UAT)", "Real tasks by students, mentors, PO, supervisors", "Scripted scenarios", "Stakeholders"]],
  [2.6, 5.2, 4.8, 3.8], size=9, bold_first=True)
P("Entry criteria: module code complete, unit tests written. Exit criteria: 100% of Must test cases pass, no open "
  "Critical or High defects, traceability matrix fully covered.", bold_lead="Entry / exit. ")
P("The automated tests run against a reference prototype of the business rules (prototype/ims_core.py) using "
  "Python unittest. The prototype is part of this submission so the results can be reproduced.",
  bold_lead="Environment. ")

H("6.2 Test Cases and Results (automated)", 2)
TC = [
    ("TC-01", "Duration", "FR-03", "Start 04-Jan, end +28 days (min boundary)", "Accepted, 28 days"),
    ("TC-02", "Duration", "FR-03", "End +27 days", "Rejected: below minimum"),
    ("TC-03", "Duration", "FR-03", "End +168 days (max boundary)", "Accepted, 168 days"),
    ("TC-04", "Duration", "FR-03", "End +169 days", "Rejected: above maximum"),
    ("TC-05", "Duration", "FR-03", "End date before start date", "Rejected"),
    ("TC-06", "Marks", "FR-12", "Mark = 0", "Accepted"),
    ("TC-07", "Marks", "FR-12", "Mark = 100", "Accepted"),
    ("TC-08", "Marks", "FR-12", "Mark = −1", "Rejected"),
    ("TC-09", "Marks", "FR-12", "Mark = 100.5", "Rejected"),
    ("TC-10", "Marks", "FR-12", "\"abc\", empty, null, boolean", "Rejected: must be numeric"),
    ("TC-11", "Marks", "FR-12", "Mark entered by a non-assigned mentor", "Rejected"),
    ("TC-12", "Marks", "FR-13", "Second submission after lock", "Rejected: correction required"),
    ("TC-13", "Marks", "FR-13", "Correction by mentor / with blank reason / by PO with reason", "Rejected / rejected / accepted"),
    ("TC-14", "Doc status", "FR-04/05", "Submit → reject → resubmit → verify", "VERIFIED, 4 history entries"),
    ("TC-15", "Doc status", "FR-05", "Verify a PENDING document", "Rejected: illegal transition"),
    ("TC-16", "Doc status", "FR-05", "Student tries to verify own document", "Rejected: PO only"),
    ("TC-17", "Doc status", "FR-06", "Approve internship with unverified documents", "Rejected"),
    ("TC-18", "Doc status", "FR-06", "Approve with offer letter and NOC verified", "Status ACTIVE"),
    ("TC-19", "Workflow", "FR-14", "Mark 39 vs 40 (attendance 90%)", "Review: yes / no"),
    ("TC-20", "Workflow", "FR-14", "Attendance 74.9% vs 75% (mark 80)", "Review: yes / no"),
    ("TC-21", "Workflow", "FR-15", "Pending 7 days vs 8 days after due", "Overdue: no / yes"),
    ("TC-22", "Workflow", "FR-21", "Complete with pending checkpoint, then no certificate, then all met", "Rejected, rejected, COMPLETED"),
    ("TC-23", "Workflow", "FR-21", "All met except attendance 70%", "Rejected"),
    ("TC-24", "Company", "FR-08", "\"INFOTECH SOLUTIONS PRIVATE LIMITED\", Mumbai vs existing \"Infotech Solutions Pvt. Ltd.\"", "Duplicate found"),
    ("TC-25", "Company", "FR-08", "Different name, same GSTIN (lower case)", "Duplicate found"),
    ("TC-26", "Company", "FR-08", "Same name, different city", "Not a duplicate"),
    ("TC-27", "Estimation", "Capacity", "8 × 60 × 2 + 10% reviews", "1,008"),
    ("TC-28", "Schedule", "Plan", "Task network from the brief", "30 days; A-B-D-E-F; C slack 1"),
    ("TC-29", "Risk", "Risk", "Four risks from the brief", "Order R1, R3, R2, R4"),
    ("TC-30", "Metrics", "FR-17", "1 of 2 completed; 1 of 2 due checkpoints pending", "50%, 50%, 1 overdue"),
]
T(["ID", "Area", "Req.", "Input / condition", "Expected", "Result"],
  [list(t) + [TEST_STATUS.get(t[0], "Not run")] for t in TC], [1.3, 1.7, 1.5, 6.0, 4.4, 1.5], size=8,
  bold_first=True, highlight=lambda r: r[-1] != "Pass")

H("6.3 Execution Summary", 2)
T(["Metric", "Value"],
  [["Run date", RUN_DATE], ["Automated test cases", str(N_TOTAL)], ["Passed", str(N_PASS)],
   ["Failed", str(N_TOTAL - N_PASS)], ["Pass rate", f"{100 * N_PASS / N_TOTAL:.0f}%"],
   ["Raw log", "prototype/test_results.txt (Appendix A)"]], [6.0, 10.4], bold_first=True)

H("6.4 Planned System and Acceptance Tests (manual)", 2)
P("These cover requirements that need the full web application and are scheduled for days 26–30. They are "
  "planned, not yet executed.")
T(["ID", "Req.", "Scenario", "Expected result", "Status"],
  [["ST-01", "FR-01, FR-19", "Log in as each of the five roles; open another role's page by URL", "Access denied (HTTP 403)", "Planned"],
   ["ST-02", "FR-07", "PO creates, edits and searches a company", "Saved and searchable", "Planned"],
   ["ST-03", "FR-09", "Assign a 16th student to a mentor with load 15", "Warning shown", "Planned"],
   ["ST-04", "FR-10", "Supervisor submits week-3 attendance from a phone", "Attendance % updated", "Planned"],
   ["ST-05", "FR-11", "Activate internship", "Two checkpoints with correct due dates", "Planned"],
   ["ST-06", "FR-16", "Student views marks after publication", "Own marks only", "Planned"],
   ["ST-07", "FR-18", "Export department report to PDF and Excel", "Files match dashboard figures", "Planned"],
   ["ST-08", "FR-20", "Import CSV with 5 invalid rows", "Valid rows imported; 5 listed with reasons", "Planned"],
   ["ST-09", "NFR-01", "Load test with 200 virtual users at deadline", "95th percentile ≤ 3 s", "Planned"]],
  [1.3, 2.2, 6.0, 4.6, 2.3], size=8.5, bold_first=True)

H("6.5 Defect Log", 2)
P(f"No execution defects: all {N_TOTAL} automated tests passed on the first run. The defects below were found "
  "through static testing: reviews of the brief, the requirements and the design during this project. Each was "
  "fixed or resolved before the tests were run.")
T(["ID", "Found in", "Description", "Severity", "Resolution", "Status"],
  [["DEF-01", "Requirements review", "Brief gives no minimum or maximum internship duration, so the duration rule "
    "could not be tested.", "High", "Assumption A1 (28–168 days) added as BR-01; flagged for placement-cell confirmation.", "Closed"],
   ["DEF-02", "Requirements review", "\"Additional review\" is ambiguous: one extra checkpoint or a repeat of both.",
    "Medium", "Assumption A2 adopted; both readings shown in the sensitivity table (1,008 vs 1,056).", "Closed"],
   ["DEF-03", "Risk analysis", "R1 and R3 tie at exposure 3.0, so the ranking is undefined.", "Medium",
    "Tie-break by higher impact (A6); R1 ranked first.", "Closed"],
   ["DEF-04", "Design review", "No rule defined who may change a mark after it is locked.", "High",
    "Correction workflow added (FR-13, BR-08) and covered by TC-13.", "Closed"],
   ["DEF-05", "UML review", "In SD-1 the duplicate-company query was drawn inside an opt frame, but the query always runs.",
    "Low", "Frame moved to wrap only \"insert new company\" under [no match].", "Closed"]],
  [1.4, 2.5, 4.8, 1.5, 5.0, 1.2], size=8, bold_first=True)
pagebreak()

# ================================================================== 7. RISK
H("7. Deliverable 6: Risk Register & Closure Note", 1)
H("7.1 Risk Register", 2)
owners = {"R1": "Placement Officer", "R2": "Faculty Mentor / PO", "R3": "Department coordinator", "R4": "Administrator"}
T(["Rank", "ID", "Risk", "P", "I", "Exposure", "Level", "Owner"],
  [[i, r["id"], r["name"], r["p"], r["i"], f"{r['exposure']:.1f}",
    "High-medium" if r["exposure"] >= 2.5 else "Medium" if r["exposure"] >= 1.5 else "Low", owners[r["id"]]]
   for i, r in enumerate(RISKS, 1)],
  [1.2, 1.0, 4.4, 1.0, 1.0, 1.8, 2.4, 3.6], size=9)
P("Exposure = P × I: R1 0.5 × 6 = 3.0; R3 0.6 × 5 = 3.0; R2 0.3 × 8 = 2.4; R4 0.3 × 5 = 1.5. R1 and R3 tie; R1 "
  "ranks higher because a missing document has the larger impact (6 vs 5). It blocks approval and completion for "
  "that student. R2 has the highest single impact (8), so it is watched closely despite its lower probability.",
  bold_lead="Ranking by exposure. ")
IMG("risk_matrix.png", 12.5, "Risk matrix: probability against impact, shaded by exposure")

H("7.2 RMMM Plan (Mitigation, Monitoring, Management)", 2)
RM = [
    ("R1 Missing internship documents", "Mandatory checklist at registration; internship cannot go ACTIVE until "
     "documents are verified (FR-06); templates and a deadline 7 days before the start date.",
     "Document backlog metric (M5); weekly missing-documents report per department.",
     "PO contacts the student; approval held; escalation to HOD after 7 days; provisional approval only with written deadline."),
    ("R3 Delayed mentor feedback", "Automatic reminders before and on the due date (FR-15); mentor load cap (FR-09); "
     "mobile-friendly mark entry.",
     "Evaluation pending rate (M2), overdue count (M3), mean turnaround (M4) reviewed weekly.",
     "Escalate to HOD at 7 days overdue; reassign to a backup mentor at 14 days."),
    ("R2 Incorrect evaluation marks", "Validation 0–100 (BR-02); rubric totals computed by the system; confirm screen; "
     "locking after submission.",
     "Mark-correction rate (M7); outlier report for marks more than 2 standard deviations from the department mean.",
     "Correction workflow with PO approval and audit log (FR-13, BR-08); 7-day student grievance window."),
    ("R4 Duplicate company records", "Unique GSTIN; normalised name + city check (FR-08); companies chosen from a list.",
     "Duplicates-blocked count (M8); monthly duplicate scan.",
     "Admin merge tool re-links internships to the surviving record; merge is logged."),
]
T(["Risk (by rank)", "Mitigation (reduce P or I)", "Monitoring (early warning)", "Management (if it occurs)"],
  [list(r) for r in RM], [3.0, 4.6, 4.2, 4.6], size=8.5, bold_first=True)

H("7.3 Monitoring & Control Metrics", 2)
P("These metrics meet the objective to define internship-completion and evaluation-pending metrics. They are shown "
  "on the PO dashboard (FR-17) and verified by TC-30.")
T(["ID", "Metric", "Formula", "Target", "Action trigger"],
  [["M1", "Internship completion rate", "Completed ÷ registered internships × 100", "≥ 95% at term end", "< 85% two weeks before term end"],
   ["M2", "Evaluation pending rate", "Pending checkpoints past due ÷ checkpoints due × 100", "≤ 10%", "> 20% in any department"],
   ["M3", "Overdue evaluations", "Count pending > 7 days after due", "0", "Any → reminder + escalation"],
   ["M4", "Mentor feedback turnaround", "Mean days from due date to submission", "≤ 5 days", "> 7 days"],
   ["M5", "Document verification backlog", "Submitted, not verified > 3 days ÷ submitted", "≤ 5%", "> 10%"],
   ["M6", "Additional review rate", "Additional checkpoints ÷ students", "≈ 10% (plan)", "> 15% → re-plan capacity"],
   ["M7", "Mark correction rate", "Corrections ÷ evaluated checkpoints", "< 2%", "> 5% → rubric review"],
   ["M8", "Duplicate companies blocked", "Count per month", "Trend falling", "Rising → retrain PO staff"]],
  [1.0, 3.4, 5.0, 2.6, 4.4], size=8.5, bold_first=True)

H("7.4 Project Closure Note", 2)
T(["Deliverable", "Contents", "Status"],
  [["1. SRS", "Elicitation plan, 21 FRs, 8 business rules, 12 NFRs, traceability matrix", "Complete"],
   ["2. UML package", "Use case, class, 2 sequence, 2 activity, 1 state diagram + consistency check", "Complete"],
   ["3. Project plan", "WBS, network diagram, CPM table, Gantt chart, milestones", "Complete"],
   ["4. Capacity analysis", "1,008 checkpoints, window breakdown, sensitivity, workload", "Complete"],
   ["5. Test plan & evidence", f"{N_TOTAL} automated tests ({N_PASS} passed), 9 planned system/UAT tests, defect log", "Complete"],
   ["6. Risk register & closure", "Ranked register, risk matrix, RMMM, metrics, lessons learned", "Complete"]],
  [3.8, 10.0, 2.6], size=9, bold_first=True)
P("Open items to confirm with the placement cell before development starts: assumptions A1 to A5 (duration "
  "limits, meaning of additional review, review triggers, marks scale, overdue period).", bold_lead="Open items. ")

H("7.5 Lessons Learned", 2)
B([("Resolve ambiguity early. ", "Three of the five defects came from gaps in the brief (duration limits, meaning of "
    "\"additional review\", risk ties). Writing them down as numbered assumptions kept every deliverable consistent."),
   ("Make rules executable. ", "Writing business rules as code with tests exposed a missing rule (who may correct a "
    "locked mark) that a text-only SRS had not revealed."),
   ("Watch the near-critical path. ", "The Company Module has only 1 day of slack, so in practice the project has "
    "almost no schedule buffer. A real plan should add a contingency buffer before go-live."),
   ("Front-load the longest critical task. ", "Starting the Evaluation Module design early protects the 8-day "
    "critical task."),
   ("Rank risks by more than one number. ", "Equal exposure scores hide different consequences; the impact "
    "tie-break and close monitoring of the high-impact R2 make the register more useful."),
   ("Review diagrams for meaning, not only appearance. ", "The UML review caught a semantic error (DEF-05) that "
    "looked correct at first glance.")])
pagebreak()

# ================================================================== APPENDIX
H("Appendix A: Automated Test Log", 1)
P(f"Command: python -m unittest test_ims -v   (run in prototype/, {RUN_DATE})", size=9, color=GREY)
for line in TEST_LOG.splitlines():
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    rr = p.add_run(line); rr.font.name = "Courier New"; rr.font.size = Pt(7.5)
H("Appendix B: Files in this Submission", 1)
T(["Path", "Contents"],
  [["Case Study 155 - SITES Project Report.docx / .pdf", "This report (all six deliverables)"],
   ["diagrams/", "All 12 diagrams as high-resolution PNG"],
   ["prototype/ims_core.py", "Reference implementation of the business rules, CPM, capacity and risk calculations"],
   ["prototype/test_ims.py", "30 automated test cases (TC-01 to TC-30)"],
   ["prototype/test_results.txt", "Raw output of the latest test run"],
   ["build/diagrams.py, build/report.py", "Scripts that regenerate the diagrams and this report"]],
  [7.0, 9.4], size=9)

doc.save(OUT)
print("saved", OUT, f"tests {N_PASS}/{N_TOTAL}")
