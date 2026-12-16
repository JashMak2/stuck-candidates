"""Regression tests for findings 2, 3 and 4 of the recheck, on the real column layout.

    python3 -m unittest tests/test_recheck.py -v

Tests named "control" guard behaviour that already works, so a fix does not break it.
"""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_review import ROOT, Run

HEADER = "Candidate Name,Email,Job Title,Hiring Manager,Status,Status Date,Assessment Score\n"


class RecheckTest(unittest.TestCase):
    def run_tool(self, *lines):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        source = Path(temp.name) / "export.csv"
        source.write_text(HEADER + "".join(line + "\n" for line in lines), encoding="utf-8")
        out = Path(temp.name) / "out"
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
        done = subprocess.run(
            [sys.executable, "stuck_candidates.py", str(source),
             "--as-of", "2026-12-01", "--out", str(out)],
            cwd=ROOT, env=env, capture_output=True, encoding="utf-8", timeout=30)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn("Traceback", done.stderr)
        return Run(done, out)

    def assert_one_stuck_for_mo(self, run, name):
        self.assertEqual((run.count("Rows read"), run.count("Stuck"), run.count("Problem")),
                         (1, 1, 0), run.stdout)
        self.assertIn(name, run.drafts.get("Mo Reyes", ""))

    # Finding 2: a row that leaves off its last, empty cell

    def test_2_row_without_trailing_comma_is_read(self):
        run = self.run_tool("Ann Lee,ann@example.com,Plumber,Mo Reyes,Offer Sent,2026-11-01")
        self.assert_one_stuck_for_mo(run, "Ann Lee")

    def test_2_control_row_with_trailing_comma(self):
        run = self.run_tool("Ann Lee,ann@example.com,Plumber,Mo Reyes,Offer Sent,2026-11-01,")
        self.assert_one_stuck_for_mo(run, "Ann Lee")

    # Finding 3: an unquoted comma when the score is blank

    def assert_malformed(self, run):
        self.assertEqual((run.count("Rows read"), run.count("Problem")), (1, 1), run.stdout)
        self.assertNotIn("Plumber", run.drafts, "a draft was written to the job title")
        self.assertNotRegex(run.report, r"<h2>Plumber</h2>")
        self.assertRegex(run.text, r"(?i)malformed|too many|unquoted comma|extra (cell|column|field)")

    def test_3_unquoted_comma_with_blank_score(self):
        self.assert_malformed(self.run_tool(
            "Smith, John,john@example.com,Plumber,Mo Reyes,Offer Sent,2026-11-01,"))

    def test_3_control_unquoted_comma_with_score(self):
        self.assert_malformed(self.run_tool(
            "Smith, John,john@example.com,Plumber,Mo Reyes,Offer Sent,2026-11-01,85"))

    def test_3_control_quoted_comma(self):
        run = self.run_tool('"Smith, John",john@example.com,Plumber,Mo Reyes,Offer Sent,2026-11-01,')
        self.assert_one_stuck_for_mo(run, "Smith, John")

    def test_3_control_spare_empty_cell(self):
        run = self.run_tool("Ann Lee,ann@example.com,Plumber,Mo Reyes,Offer Sent,2026-11-01,85,")
        self.assert_one_stuck_for_mo(run, "Ann Lee")

    # Finding 4: a dummy address shared by different people

    def test_4_dummy_address_does_not_hide_overdue_people(self):
        row = "%s,noemail@noemail.com,Plumber,Mo Reyes,Offer Sent,%s,"
        run = self.run_tool(row % ("Ann Lee", "2026-11-01"), row % ("Ben Kim", "2026-11-01"),
                            row % ("Cal Diaz", "2026-11-01"), row % ("Dee Fox", "2026-11-30"))
        # Not merging them, or merging but listing each as stuck, both pass.
        draft = run.drafts.get("Mo Reyes", "")
        stuck = re.search(r"^STUCK \(\d+\)$(.*?)(?=^[A-Z][A-Z ]+\(\d+\)$|^Thank you$)",
                          draft, re.M | re.S)
        self.assertTrue(stuck, "no STUCK section in the draft:\n" + draft)
        for name in ("Ann Lee", "Ben Kim", "Cal Diaz"):
            self.assertRegex(stuck.group(1), r"(?m)^- %s," % name)


if __name__ == "__main__":
    unittest.main()
