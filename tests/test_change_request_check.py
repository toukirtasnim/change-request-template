"""Tests for change_request_check.py. Standard library only."""
import csv
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date

ROOT = os.path.join(os.path.dirname(__file__), "..")
SPEC = importlib.util.spec_from_file_location(
    "change_request_check", os.path.join(ROOT, "change_request_check.py"))
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)

TODAY = date(2026, 12, 12)
HEADER = checker.REQUIRED_COLUMNS


def valid_row(**overrides):
    row = {
        "cr_id": "CR-001", "title": "Add offline mode",
        "date_raised": "2026-12-01", "raised_by": "Priya Nair",
        "category": "Scope", "description": "Tills work offline",
        "reason": "Outages lost sales", "impact_scope": "Till software",
        "impact_days": "5", "impact_cost": "10000", "priority": "High",
        "status": "Approved", "decision_date": "2026-12-05",
        "approved_by": "Maya Chen", "implementation_status": "In progress",
        "baseline_updated": "Yes", "notes": "",
    }
    row.update(overrides)
    return row


def pending_row(**overrides):
    base = {"status": "Proposed", "decision_date": "", "approved_by": "",
            "implementation_status": "Not started", "baseline_updated": "No"}
    base.update(overrides)
    return valid_row(**base)


def run_check(rows, aging=14):
    return checker.check(rows, TODAY, aging)


class CheckTests(unittest.TestCase):
    def test_valid_approved_row_passes(self):
        errors, warnings, summary = run_check([valid_row()])
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])
        self.assertEqual(summary["baseline_days"], 5)
        self.assertEqual(summary["baseline_cost"], 10000)

    def test_missing_and_malformed_ids(self):
        errors, _, _ = run_check([valid_row(cr_id="")])
        self.assertTrue(any("missing cr_id" in e for e in errors))
        for bad in ("CR-1", "cr-001", "CHANGE-001", "CR 001"):
            errors, _, _ = run_check([valid_row(cr_id=bad)])
            self.assertTrue(any("not well-formed" in e for e in errors), bad)

    def test_four_digit_id_is_fine(self):
        errors, _, _ = run_check([valid_row(cr_id="CR-1000")])
        self.assertEqual(errors, [])

    def test_duplicate_id(self):
        errors, _, _ = run_check([valid_row(),
                                  valid_row(title="Another change")])
        self.assertTrue(any("duplicate cr_id" in e for e in errors))

    def test_required_fields(self):
        for field in ("title", "raised_by", "description", "reason"):
            errors, _, _ = run_check([valid_row(**{field: ""})])
            self.assertTrue(any(f"missing {field}" in e for e in errors), field)

    def test_enum_validation(self):
        for field, bad in (("category", "Money"), ("priority", "Urgent"),
                           ("status", "approvedd"),
                           ("implementation_status", "Doing"),
                           ("baseline_updated", "Maybe")):
            errors, _, _ = run_check([valid_row(**{field: bad})])
            self.assertTrue(any(f"invalid {field}" in e for e in errors), field)

    def test_enums_are_case_insensitive(self):
        errors, warnings, _ = run_check([valid_row(
            category="scope", priority="high", status="approved",
            implementation_status="in progress", baseline_updated="yes")])
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_approved_needs_approver_and_decision_date(self):
        errors, _, _ = run_check([valid_row(approved_by="")])
        self.assertTrue(any("no approved_by" in e for e in errors))
        errors, _, _ = run_check([valid_row(decision_date="")])
        self.assertTrue(any("no decision_date" in e for e in errors))

    def test_implemented_needs_approver_too(self):
        errors, _, _ = run_check([valid_row(
            status="Implemented", implementation_status="Done",
            approved_by="")])
        self.assertTrue(any("no approved_by" in e for e in errors))

    def test_approved_needs_quantified_impact(self):
        errors, _, _ = run_check([valid_row(impact_days="", impact_cost="")])
        self.assertTrue(any("no quantified impact" in e for e in errors))

    def test_zero_impact_is_quantified(self):
        errors, warnings, _ = run_check(
            [valid_row(impact_days="0", impact_cost="0")])
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_one_blank_impact_warns_but_passes(self):
        errors, warnings, summary = run_check([valid_row(impact_days="")])
        self.assertEqual(errors, [])
        self.assertTrue(any("impact_days is blank" in w for w in warnings))
        self.assertEqual(summary["baseline_cost"], 10000)

    def test_non_numeric_impact_is_named_error(self):
        for bad in ("five", "12,000", "$100", "nan", "inf"):
            errors, _, _ = run_check([valid_row(impact_cost=bad)])
            self.assertTrue(any("not a number" in e for e in errors), bad)

    def test_negative_impact_counts_as_saving(self):
        _, _, summary = run_check([valid_row(impact_days="-3",
                                             impact_cost="-2500")])
        self.assertEqual(summary["baseline_days"], -3)
        self.assertEqual(summary["baseline_cost"], -2500)

    def test_baseline_totals_are_approved_only(self):
        rows = [valid_row(),
                valid_row(cr_id="CR-002", title="Implemented one",
                          status="Implemented", implementation_status="Done",
                          impact_days="2", impact_cost="500"),
                pending_row(cr_id="CR-003", title="Pending one",
                            impact_days="99", impact_cost="99000"),
                valid_row(cr_id="CR-004", title="Rejected one",
                          status="Rejected", implementation_status="N/A",
                          baseline_updated="No",
                          impact_days="99", impact_cost="99000"),
                valid_row(cr_id="CR-005", title="Deferred one",
                          status="Deferred", implementation_status="N/A",
                          baseline_updated="No",
                          impact_days="99", impact_cost="99000")]
        errors, _, summary = run_check(rows)
        self.assertEqual(errors, [])
        self.assertEqual(summary["baseline_days"], 7)
        self.assertEqual(summary["baseline_cost"], 10500)
        self.assertEqual(summary["approved"], 2)
        self.assertEqual(summary["pending"], 1)

    def test_approval_rate_excludes_deferred_and_pending(self):
        rows = [valid_row(),
                valid_row(cr_id="CR-002", title="Rejected one",
                          status="Rejected", implementation_status="N/A",
                          baseline_updated="No"),
                valid_row(cr_id="CR-003", title="Deferred one",
                          status="Deferred", implementation_status="N/A",
                          baseline_updated="No"),
                pending_row(cr_id="CR-004", title="Pending one")]
        _, _, summary = run_check(rows)
        self.assertAlmostEqual(summary["approval_rate"], 0.5)

    def test_approval_rate_none_when_nothing_decided(self):
        _, _, summary = run_check([pending_row()])
        self.assertIsNone(summary["approval_rate"])

    def test_rejected_or_deferred_must_not_update_baseline(self):
        for status in ("Rejected", "Deferred"):
            errors, _, _ = run_check([valid_row(
                status=status, implementation_status="N/A",
                baseline_updated="Yes")])
            self.assertTrue(any("only approved changes" in e
                                for e in errors), status)

    def test_pending_must_not_update_baseline_or_start_work(self):
        errors, _, _ = run_check([pending_row(baseline_updated="Yes")])
        self.assertTrue(any("before approval" in e for e in errors))
        errors, _, _ = run_check(
            [pending_row(implementation_status="In progress")])
        self.assertTrue(any("work started before approval" in e
                            for e in errors))

    def test_pending_with_decision_recorded_is_inconsistent(self):
        errors, _, _ = run_check([pending_row(approved_by="Maya Chen")])
        self.assertTrue(any("already has a decision" in e for e in errors))

    def test_implemented_must_be_done_and_in_baseline(self):
        errors, _, _ = run_check([valid_row(
            status="Implemented", implementation_status="In progress")])
        self.assertTrue(any("use Done" in e for e in errors))
        errors, _, _ = run_check([valid_row(
            status="Implemented", implementation_status="Done",
            baseline_updated="No")])
        self.assertTrue(any("baseline no longer" in e for e in errors))

    def test_approved_but_done_should_be_implemented(self):
        errors, _, _ = run_check([valid_row(implementation_status="Done")])
        self.assertTrue(any("mark it Implemented" in e for e in errors))

    def test_approved_baseline_not_updated_warns(self):
        errors, warnings, _ = run_check([valid_row(baseline_updated="No")])
        self.assertEqual(errors, [])
        self.assertTrue(any("baseline_updated is No" in w for w in warnings))

    def test_decision_before_raised_is_error(self):
        errors, _, _ = run_check([valid_row(decision_date="2026-11-30")])
        self.assertTrue(any("before date_raised" in e for e in errors))

    def test_future_decision_is_error(self):
        errors, _, _ = run_check([valid_row(decision_date="2026-12-20")])
        self.assertTrue(any("in the future" in e for e in errors))

    def test_bad_dates_are_named_errors(self):
        errors, _, _ = run_check([valid_row(date_raised="01/12/2026")])
        self.assertTrue(any("invalid date_raised" in e for e in errors))
        errors, _, _ = run_check([valid_row(decision_date="2026-02-30")])
        self.assertTrue(any("invalid decision_date" in e for e in errors))
        errors, _, _ = run_check([valid_row(date_raised="")])
        self.assertTrue(any("missing date_raised" in e for e in errors))

    def test_future_date_raised_warns(self):
        _, warnings, _ = run_check([pending_row(date_raised="2026-12-20")])
        self.assertTrue(any("date_raised" in w and "future" in w
                            for w in warnings))

    def test_aging_pending_flagged_and_configurable(self):
        old = pending_row(date_raised="2026-11-01")
        _, warnings, summary = run_check([old])
        self.assertTrue(any("pending 41 days" in w for w in warnings))
        self.assertEqual(summary["oldest_pending_days"], 41)
        self.assertEqual(summary["oldest_pending_id"], "CR-001")
        _, warnings, _ = run_check([old], aging=60)
        self.assertFalse(any("pending 41" in w for w in warnings))

    def test_fresh_pending_not_flagged(self):
        _, warnings, _ = run_check([pending_row(date_raised="2026-12-08")])
        self.assertEqual(warnings, [])

    def test_duplicate_title_warns(self):
        _, warnings, _ = run_check([valid_row(),
                                    pending_row(cr_id="CR-002")])
        self.assertTrue(any("same title" in w for w in warnings))

    def test_critical_pending_warns(self):
        _, warnings, _ = run_check([pending_row(priority="Critical")])
        self.assertTrue(any("Critical" in w for w in warnings))

    def test_blocked_approved_warns(self):
        _, warnings, _ = run_check(
            [valid_row(implementation_status="Blocked")])
        self.assertTrue(any("Blocked" in w for w in warnings))

    def test_missing_impact_scope_warns(self):
        _, warnings, _ = run_check([valid_row(impact_scope="")])
        self.assertTrue(any("impact_scope" in w for w in warnings))

    def test_rejected_without_decision_record_warns(self):
        _, warnings, _ = run_check([valid_row(
            status="Rejected", implementation_status="N/A",
            baseline_updated="No", decision_date="", approved_by="")])
        self.assertTrue(any("no decision_date" in w for w in warnings))
        self.assertTrue(any("no approved_by" in w for w in warnings))


class FileAndCliTests(unittest.TestCase):
    def write_csv(self, rows, header=HEADER, encoding="utf-8"):
        handle = tempfile.NamedTemporaryFile(
            "w", newline="", suffix=".csv", delete=False, encoding=encoding)
        writer = csv.DictWriter(handle, fieldnames=header,
                                extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
        handle.close()
        self.addCleanup(os.unlink, handle.name)
        return handle.name

    def write_text(self, text, encoding="utf-8"):
        handle = tempfile.NamedTemporaryFile(
            "w", suffix=".csv", delete=False, encoding=encoding)
        handle.write(text)
        handle.close()
        self.addCleanup(os.unlink, handle.name)
        return handle.name

    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = checker.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_clean_example_is_ready_with_known_totals(self):
        path = os.path.join(ROOT, "examples", "clean-change-request.csv")
        code, out, _ = self.run_cli([path, "--today", "2026-12-12"])
        self.assertEqual(code, 0)
        self.assertIn("READY: 10 change request(s) -- 2 pending, 2 approved, "
                      "3 implemented, 2 rejected, 1 deferred", out)
        self.assertIn("+10 day(s), +32,700 cost", out)

    def test_root_template_matches_clean_example(self):
        code, out, _ = self.run_cli(
            [os.path.join(ROOT, "change-request.csv"),
             "--strict", "--today", "2026-12-12"])
        self.assertEqual(code, 0, out)

    def test_broken_example_fails_with_named_errors(self):
        path = os.path.join(ROOT, "examples", "broken-change-request.csv")
        code, out, _ = self.run_cli([path, "--today", "2026-12-12"])
        self.assertEqual(code, 1)
        self.assertIn("NOT READY: 8 change request(s)", out)
        self.assertEqual(out.count("ERROR:"), 20)
        self.assertEqual(out.count("Warning:"), 3)

    def test_missing_file_exit_2(self):
        code, _, err = self.run_cli(["/nonexistent/nope.csv"])
        self.assertEqual(code, 2)
        self.assertIn("file not found", err)

    def test_empty_file_exit_2(self):
        code, _, err = self.run_cli([self.write_text("")])
        self.assertEqual(code, 2)
        self.assertIn("empty", err)

    def test_header_only_blank_template_exit_2(self):
        code, _, err = self.run_cli(
            [os.path.join(ROOT, "examples", "blank-change-request.csv")])
        self.assertEqual(code, 2)
        self.assertIn("blank", err)

    def test_missing_column_exit_2(self):
        header = [c for c in HEADER if c != "approved_by"]
        code, _, err = self.run_cli([self.write_csv([valid_row()], header)])
        self.assertEqual(code, 2)
        self.assertIn("missing column(s): approved_by", err)

    def test_duplicate_header_exit_2(self):
        text = ",".join(HEADER + ["title"]) + "\n"
        code, _, err = self.run_cli([self.write_text(text)])
        self.assertEqual(code, 2)
        self.assertIn("duplicate column(s): title", err)

    def test_extra_fields_exit_2(self):
        text = ",".join(HEADER) + "\n" + ",".join(
            ["x"] * (len(HEADER) + 1)) + "\n"
        code, _, err = self.run_cli([self.write_text(text)])
        self.assertEqual(code, 2)
        self.assertIn("more fields than the header", err)

    def test_unknown_column_warns_and_strict_fails(self):
        path = self.write_text(
            ",".join(HEADER + ["team"]) + "\n" + ",".join(
                [valid_row()[c] for c in HEADER] + ["Retail"]) + "\n")
        code, out, _ = self.run_cli([path, "--today", "2026-12-12"])
        self.assertEqual(code, 0)
        self.assertIn("unknown column(s): team", out)
        code, _, _ = self.run_cli([path, "--today", "2026-12-12", "--strict"])
        self.assertEqual(code, 1)

    def test_bom_and_unicode_are_handled(self):
        row = valid_row(title="Café till upgrade — naïve test",
                        raised_by="Zoë Åberg")
        path = self.write_csv([row], encoding="utf-8-sig")
        code, out, _ = self.run_cli([path, "--today", "2026-12-12"])
        self.assertEqual(code, 0, out)

    def test_blank_lines_are_skipped(self):
        path = self.write_csv([valid_row()])
        with open(path, "a", encoding="utf-8") as handle:
            handle.write("\n\n")
        code, out, _ = self.run_cli([path, "--today", "2026-12-12"])
        self.assertEqual(code, 0, out)

    def test_column_order_can_differ(self):
        header = list(reversed(HEADER))
        code, out, _ = self.run_cli(
            [self.write_csv([valid_row()], header), "--today", "2026-12-12"])
        self.assertEqual(code, 0, out)

    def test_strict_turns_aging_warning_into_failure(self):
        path = self.write_csv([pending_row(date_raised="2026-11-01")])
        code, _, _ = self.run_cli([path, "--today", "2026-12-12"])
        self.assertEqual(code, 0)
        code, _, _ = self.run_cli([path, "--today", "2026-12-12", "--strict"])
        self.assertEqual(code, 1)
        code, _, _ = self.run_cli([path, "--today", "2026-12-12",
                                   "--aging-days", "60", "--strict"])
        self.assertEqual(code, 0)

    def test_json_output_shape_and_budget(self):
        path = os.path.join(ROOT, "examples", "clean-change-request.csv")
        code, out, _ = self.run_cli([path, "--today", "2026-12-12", "--json",
                                     "--budget", "500000",
                                     "--contingency", "50000"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertTrue(payload["ready"])
        self.assertEqual(payload["total"], 10)
        self.assertEqual(payload["baseline_days"], 10)
        self.assertEqual(payload["baseline_cost"], 32700)
        self.assertAlmostEqual(payload["approval_rate"], 5 / 7)
        self.assertEqual(payload["oldest_pending_id"], "CR-006")
        self.assertEqual(payload["oldest_pending_days"], 4)
        self.assertAlmostEqual(payload["budget_percent_consumed"], 6.54)
        self.assertAlmostEqual(payload["contingency_percent_consumed"], 65.4)
        self.assertEqual(payload["errors"], [])

    def test_budget_lines_in_text_output(self):
        path = os.path.join(ROOT, "examples", "clean-change-request.csv")
        code, out, _ = self.run_cli([path, "--as-of", "2026-12-12",
                                     "--budget", "500000",
                                     "--contingency", "50000"])
        self.assertEqual(code, 0)
        self.assertIn("6.5% of the 500,000 budget", out)
        self.assertIn("65.4% of the 50,000 contingency", out)

    def test_bad_today_and_negative_aging_exit_2(self):
        path = self.write_csv([valid_row()])
        code, _, err = self.run_cli([path, "--today", "12-12-2026"])
        self.assertEqual(code, 2)
        self.assertIn("not YYYY-MM-DD", err)
        code, _, err = self.run_cli([path, "--aging-days", "-1"])
        self.assertEqual(code, 2)
        self.assertIn("aging-days", err)

    def test_bad_budget_is_rejected(self):
        path = self.write_csv([valid_row()])
        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                checker.main([path, "--budget", "0"])
        self.assertEqual(caught.exception.code, 2)

    def test_report_written_with_baseline_and_pending(self):
        path = os.path.join(ROOT, "examples", "clean-change-request.csv")
        report = path + ".report.md"
        self.addCleanup(lambda: os.path.exists(report) and os.unlink(report))
        code, _, _ = self.run_cli([path, "--today", "2026-12-12",
                                   "--report", report,
                                   "--contingency", "50000"])
        self.assertEqual(code, 0)
        with open(report, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("# Change request report", text)
        self.assertIn("Schedule: +10 day(s)", text)
        self.assertIn("Cost: +32,700", text)
        self.assertIn("Approval rate: 71.4% ((approved + implemented) / "
                      "(approved + implemented + rejected); deferred and "
                      "pending excluded)", text)
        self.assertIn("CR-006", text)
        self.assertIn("65.4% of the 50,000 contingency", text)

    def test_report_to_unwritable_path_exit_2(self):
        path = self.write_csv([valid_row()])
        code, _, err = self.run_cli(
            [path, "--report", "/nonexistent-dir/report.md"])
        self.assertEqual(code, 2)
        self.assertIn("cannot write report", err)

    def test_directory_as_input_exit_2_no_traceback(self):
        code, _, err = self.run_cli([tempfile.gettempdir()])
        self.assertEqual(code, 2)
        self.assertIn("cannot read", err)


if __name__ == "__main__":
    unittest.main()
