"""Regression tests for the accepted code review findings (numbers in the test names).

    python3 -m unittest tests/test_review.py -v

Inputs are in tests/data/review/. Where a finding allows more than one fix, the test
accepts any of them; it checks that the problem is gone, not how it was solved.
"""
import email
import html
import os
import re
import subprocess
import sys
import tempfile
import unittest
from email import policy
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "tests" / "data" / "review"


class Run:
    def __init__(self, done, out):
        self.code = done.returncode
        self.stdout = done.stdout
        self.stderr = done.stderr
        pages = list(out.rglob("report.html"))
        self.report = pages[0].read_text(encoding="utf-8") if pages else ""
        self.text = html.unescape(re.sub(r"<[^>]+>", " ", self.report))
        self.drafts = {}  # file stem (manager name) -> body
        for path in out.rglob("*.eml"):
            message = email.message_from_bytes(path.read_bytes(), policy=policy.default)
            self.drafts[path.stem] = message.get_content().replace("\r\n", "\n")

    def count(self, label):
        found = re.search(r"%s: (\d+)" % label, self.stdout)
        if not found:
            raise AssertionError("no '%s' count:\n%s%s" % (label, self.stdout, self.stderr))
        return int(found.group(1))


class ReviewTest(unittest.TestCase):
    def run_tool(self, name):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
        done = subprocess.run(
            [sys.executable, "stuck_candidates.py", str(DATA / name),
             "--as-of", "2026-12-01", "--out", temp.name],
            cwd=ROOT, env=env, capture_output=True, encoding="utf-8", timeout=30)
        self.assertNotIn("Traceback", done.stderr)
        return Run(done, Path(temp.name))

    def ok(self, name):
        run = self.run_tool(name)
        self.assertEqual(run.code, 0, run.stderr)
        return run

    def assert_all_counted_or_rejected(self, name, rows):
        run = self.run_tool(name)
        if run.code != 0:
            self.assertRegex(run.stderr, r"(?i)quote|line \d")
        else:
            self.assertEqual(run.count("Rows read"), rows, run.stdout)

    def test_01_stray_quote_last_column(self):
        self.assert_all_counted_or_rejected("stray_quote_last_column.csv", 2)

    def test_01_stray_quote_name_column(self):
        self.assert_all_counted_or_rejected("stray_quote_name.csv", 4)

    def test_02_placeholder_emails_not_merged(self):
        run = self.ok("placeholder_email.csv")
        self.assertEqual((run.count("Rows read"), run.count("Merged")), (3, 0))
        self.assertEqual(run.count("Stuck"), 2)

    def test_03_shared_email_different_names_is_flagged(self):
        run = self.ok("shared_email.csv")
        self.assertGreaterEqual(run.count("Flagged for checking"), 1)
        self.assertIn("Ann Lee", run.text)
        self.assertIn("Ben Lee", run.text)

    def test_04_blank_lines_only_is_an_error(self):
        run = self.run_tool("blank_lines_only.csv")
        self.assertNotEqual(run.code, 0, run.stdout)
        self.assertRegex(run.stderr, r"(?i)empty|header")

    # Finding 5 (semicolons) is covered by test_semicolon in test_files.py.

    def test_06_day_month_mix_warns(self):
        run = self.ok("day_month_mix.csv")
        wanted = r"(?i)day.{0,3}month|month.{0,3}day|dmy|slash_dates"
        self.assertRegex("\n".join(l for l in run.stdout.splitlines() if "WARNING" in l), wanted)
        self.assertRegex(run.text, wanted)

    def test_07_extra_date_formats(self):
        # All seven are 30 Nov 2026: one day old, so on track.
        run = self.ok("date_formats.csv")
        self.assertEqual((run.count("On track"), run.count("Stuck")), (7, 0), run.text)

    def test_08_merge_keeps_the_manager(self):
        run = self.ok("merge_loses_manager.csv")
        self.assertIn("Mo Reyes", run.drafts, "no draft for the manager")
        self.assertIn("Ann Lee", run.drafts["Mo Reyes"])

    def test_08_merge_with_two_managers_is_flagged(self):
        run = self.ok("merge_two_managers.csv")
        self.assertEqual(run.count("Flagged for checking"), 1)

    def test_09_future_date_reaches_the_manager(self):
        run = self.ok("future_problem.csv")
        self.assertEqual(run.count("Problem"), 1)
        self.assertNotIn("Nothing to action", run.text)
        self.assertIn("Mo Reyes", run.drafts, "no draft for the manager")
        self.assertIn("Ann Lee", run.drafts["Mo Reyes"])

    def test_10_far_future_interview_is_not_on_track(self):
        run = self.ok("far_future_booked.csv")
        self.assertEqual(run.count("On track"), 0)

    def test_10_future_closed_row_does_not_silently_win(self):
        run = self.ok("future_closed_beats_open.csv")
        self.assertFalse(run.count("Closed") == 1 and run.count("Flagged for checking") == 0,
                         "closed by a 2027 date with no flag")

    def test_11_stuck_entry_shows_date_and_email(self):
        run = self.ok("stuck_details.csv")
        date = r"2026-11-01|\b0?1 Nov(ember)? 2026|11/01/2026"
        for where, text in (("email", run.drafts.get("Mo Reyes", "")), ("report", run.text)):
            with self.subTest(where):
                self.assertRegex(text, date)
                self.assertIn("ann@example.com", text)

    def test_11_stuck_entry_shows_the_limit(self):
        run = self.ok("stuck_details.csv")
        limit = r"(?i)limit|(more than|over) 7|7.day"
        self.assertRegex(run.drafts.get("Mo Reyes", ""), limit)
        self.assertRegex(run.text, limit)

    def test_12_conflict_email_has_no_line_numbers(self):
        run = self.ok("conflict_closed.csv")
        self.assertNotRegex(run.drafts.get("Mo Reyes", ""), r"(?i)\bline \d")

    def test_12_closed_conflict_has_a_next_action(self):
        run = self.ok("conflict_closed.csv")
        self.assertRegex(run.drafts.get("Mo Reyes", ""), r"Next:")

    def test_13_xlsx_says_save_as_csv(self):
        run = self.run_tool("export.xlsx")
        self.assertNotEqual(run.code, 0, run.stdout)
        self.assertRegex(run.stderr, r"(?i)excel|xlsx|spreadsheet")
        self.assertRegex(run.stderr, r"(?i)csv")

    def test_13_title_line_above_header(self):
        run = self.run_tool("title_line.csv")
        if run.code == 0:
            self.assertEqual(run.count("Rows read"), 1)
        else:
            self.assertRegex(run.stderr, r"(?i)Applicant export|first line|line 1\b|title (line|row)|above the header")

    def test_14_unquoted_comma_is_reported_as_malformed(self):
        run = self.run_tool("unquoted_comma.csv")
        self.assertNotRegex(run.report, r"<h2>Plumber</h2>")
        self.assertNotIn("Plumber", run.drafts)
        self.assertRegex(run.stderr + run.text, r"(?i)comma|extra (cell|column|field|value)|too many|malformed")

    def test_15_comma_only_rows_do_not_bury_the_report(self):
        # Skipping them or listing them once are both fine; one problem per row is not.
        run = self.ok("comma_only_rows.csv")
        self.assertEqual(run.count("On track"), 1)
        self.assertLessEqual(len(re.findall(r"(?i)empty row|blank row", run.text)), 1, run.text)

    def test_16_merged_rows_are_listed(self):
        run = self.ok("merged_listed.csv")
        self.assertEqual(run.count("Merged"), 1)
        self.assertRegex(run.text, r"2026-10-05|\b0?5 Oct(ober)? 2026|10/05/2026",
                         "the merged row is not shown in the report")


if __name__ == "__main__":
    unittest.main()
