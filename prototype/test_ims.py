"""Automated test cases for SITES. Each test name carries its Test Case ID from the Test Plan."""
import unittest
from datetime import date, timedelta

from ims_core import (
    ValidationError, validate_duration, validate_mark, Document, Internship, Checkpoint,
    needs_additional_review, find_duplicate, planned_checkpoints, critical_path,
    PROJECT_TASKS, rank_risks, PROJECT_RISKS, completion_rate, evaluation_pending_rate,
    overdue_count,
)

D0 = date(2027, 1, 4)


def make_active(days=56, attendance=90):
    i = Internship("S001", "C001", D0, D0 + timedelta(days=days))
    for d in ("OFFER_LETTER", "NOC"):
        i.documents[d].transition("SUBMITTED", "STUDENT")
        i.documents[d].transition("VERIFIED", "PLACEMENT_OFFICER")
    i.approve()
    i.attendance_pct = attendance
    return i


class TestDuration(unittest.TestCase):
    def test_TC01_duration_minimum_boundary_accepted(self):
        self.assertEqual(validate_duration(D0, D0 + timedelta(days=28)), 28)

    def test_TC02_duration_below_minimum_rejected(self):
        with self.assertRaises(ValidationError):
            validate_duration(D0, D0 + timedelta(days=27))

    def test_TC03_duration_maximum_boundary_accepted(self):
        self.assertEqual(validate_duration(D0, D0 + timedelta(days=168)), 168)

    def test_TC04_duration_above_maximum_rejected(self):
        with self.assertRaises(ValidationError):
            validate_duration(D0, D0 + timedelta(days=169))

    def test_TC05_end_before_start_rejected(self):
        with self.assertRaises(ValidationError):
            validate_duration(D0, D0 - timedelta(days=1))


class TestMarks(unittest.TestCase):
    def test_TC06_mark_lower_boundary_zero_accepted(self):
        self.assertEqual(validate_mark(0), 0)

    def test_TC07_mark_upper_boundary_100_accepted(self):
        self.assertEqual(validate_mark(100), 100)

    def test_TC08_mark_negative_rejected(self):
        with self.assertRaises(ValidationError):
            validate_mark(-1)

    def test_TC09_mark_above_100_rejected(self):
        with self.assertRaises(ValidationError):
            validate_mark(100.5)

    def test_TC10_mark_non_numeric_rejected(self):
        for bad in ("abc", None, "", True):
            with self.assertRaises(ValidationError):
                validate_mark(bad)

    def test_TC11_mark_entered_only_by_assigned_mentor(self):
        c = Checkpoint(1, D0, mentor_id="M01")
        with self.assertRaises(ValidationError):
            c.submit_mark(70, mentor_id="M99")

    def test_TC12_marks_locked_after_submission(self):
        c = Checkpoint(1, D0, mentor_id="M01")
        c.submit_mark(70, "M01")
        with self.assertRaises(ValidationError):
            c.submit_mark(80, "M01")

    def test_TC13_correction_needs_officer_and_reason(self):
        c = Checkpoint(1, D0, mentor_id="M01")
        c.submit_mark(70, "M01")
        with self.assertRaises(ValidationError):
            c.correct_mark(75, "FACULTY_MENTOR", "typo")
        with self.assertRaises(ValidationError):
            c.correct_mark(75, "PLACEMENT_OFFICER", "  ")
        self.assertEqual(c.correct_mark(75, "PLACEMENT_OFFICER", "Typo in rubric total"), 75)


class TestDocumentStatus(unittest.TestCase):
    def test_TC14_valid_document_lifecycle(self):
        d = Document("NOC")
        d.transition("SUBMITTED", "STUDENT")
        d.transition("REJECTED", "PLACEMENT_OFFICER")
        d.transition("SUBMITTED", "STUDENT")
        d.transition("VERIFIED", "PLACEMENT_OFFICER")
        self.assertEqual(d.status, "VERIFIED")
        self.assertEqual(len(d.history), 4)

    def test_TC15_cannot_verify_pending_document(self):
        with self.assertRaises(ValidationError):
            Document("NOC").transition("VERIFIED", "PLACEMENT_OFFICER")

    def test_TC16_student_cannot_verify_own_document(self):
        d = Document("NOC")
        d.transition("SUBMITTED", "STUDENT")
        with self.assertRaises(ValidationError):
            d.transition("VERIFIED", "STUDENT")

    def test_TC17_approval_blocked_without_verified_documents(self):
        i = Internship("S001", "C001", D0, D0 + timedelta(days=56))
        with self.assertRaises(ValidationError):
            i.approve()

    def test_TC18_approval_allowed_with_verified_documents(self):
        self.assertEqual(make_active().status, "ACTIVE")


class TestEvaluationWorkflow(unittest.TestCase):
    def test_TC19_low_mark_triggers_additional_review(self):
        self.assertTrue(needs_additional_review(39, 90))
        self.assertFalse(needs_additional_review(40, 90))

    def test_TC20_low_attendance_triggers_additional_review(self):
        self.assertTrue(needs_additional_review(80, 74.9))
        self.assertFalse(needs_additional_review(80, 75))

    def test_TC21_overdue_after_seven_days(self):
        c = Checkpoint(1, D0, "M01")
        self.assertFalse(c.is_overdue(D0 + timedelta(days=7)))
        self.assertTrue(c.is_overdue(D0 + timedelta(days=8)))

    def test_TC22_completion_requires_all_rules(self):
        i = make_active(attendance=90)
        i.checkpoints = [Checkpoint(1, D0, "M01"), Checkpoint(2, D0, "M01")]
        i.checkpoints[0].submit_mark(72, "M01")
        with self.assertRaises(ValidationError):          # checkpoint 2 still pending
            i.complete()
        i.checkpoints[1].submit_mark(81, "M01")
        with self.assertRaises(ValidationError):          # certificate not verified
            i.complete()
        cert = i.documents["COMPLETION_CERTIFICATE"]
        cert.transition("SUBMITTED", "STUDENT")
        cert.transition("VERIFIED", "PLACEMENT_OFFICER")
        i.complete()
        self.assertEqual(i.status, "COMPLETED")

    def test_TC23_completion_blocked_by_low_attendance(self):
        i = make_active(attendance=70)
        i.checkpoints = [Checkpoint(1, D0, "M01")]
        i.checkpoints[0].submit_mark(90, "M01")
        cert = i.documents["COMPLETION_CERTIFICATE"]
        cert.transition("SUBMITTED", "STUDENT")
        cert.transition("VERIFIED", "PLACEMENT_OFFICER")
        with self.assertRaises(ValidationError):
            i.complete()


class TestCompanyRecords(unittest.TestCase):
    EXISTING = [{"name": "Infotech Solutions Pvt. Ltd.", "city": "Mumbai", "gstin": "27AAACI1234A1Z5"}]

    def test_TC24_duplicate_by_normalised_name_and_city(self):
        self.assertIsNotNone(find_duplicate({"name": "INFOTECH SOLUTIONS PRIVATE LIMITED", "city": "mumbai"},
                                            self.EXISTING))

    def test_TC25_duplicate_by_gstin(self):
        self.assertIsNotNone(find_duplicate({"name": "Different Name", "city": "Pune",
                                             "gstin": "27aaaci1234a1z5"}, self.EXISTING))

    def test_TC26_same_name_other_city_is_not_duplicate(self):
        self.assertIsNone(find_duplicate({"name": "Infotech Solutions", "city": "Pune"}, self.EXISTING))


class TestEstimationScheduleRiskMetrics(unittest.TestCase):
    def test_TC27_capacity_is_1008(self):
        self.assertEqual(planned_checkpoints(), {"students": 480, "base": 960, "additional": 48, "total": 1008})

    def test_TC28_critical_path_and_duration(self):
        r = critical_path(PROJECT_TASKS)
        self.assertEqual(r["duration"], 30)
        self.assertEqual(r["critical"], ["Requirements", "Student Module", "Evaluation Module",
                                         "Report Module", "Testing"])
        self.assertEqual(r["slack"]["Company Module"], 1)

    def test_TC29_risk_ranking_by_exposure(self):
        ids = [r["id"] for r in rank_risks(PROJECT_RISKS)]
        self.assertEqual(ids, ["R1", "R3", "R2", "R4"])

    def test_TC30_completion_and_pending_metrics(self):
        a, b = make_active(), make_active()
        a.status = "COMPLETED"
        self.assertEqual(completion_rate([a, b]), 50.0)
        today = D0 + timedelta(days=10)
        cps = [Checkpoint(1, D0, "M01"), Checkpoint(2, D0, "M01"), Checkpoint(3, D0 + timedelta(days=30), "M01")]
        cps[0].submit_mark(60, "M01")
        self.assertEqual(evaluation_pending_rate(cps, today), 50.0)   # 1 of 2 due is pending
        self.assertEqual(overdue_count(cps, today), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
