"""Multi-line notes, short and shifted rows, shared emails and the date column.

    python3 -m unittest tests/test_followups.py -v
"""
import datetime
import tempfile
import unittest
from pathlib import Path

from stuck import config, reader, records, rules

ROOT = Path(__file__).resolve().parent.parent
AS_OF = datetime.date(2026, 12, 1)
HEADER = "Candidate Name,Email,Job Title,Hiring Manager,Status,Status Date,Assessment Score"
MIDDLE = "Candidate Name,Email,Notes,Job Title,Hiring Manager,Status,Status Date,Assessment Score"
LAST = HEADER + ",Notes"


def run(header, *lines):
    cfg = config.load(ROOT / "config.ini")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "export.csv"
        path.write_bytes("\n".join((header,) + lines).encode("utf-8"))
        export = reader.read(path, statuses=set(cfg.limits) | cfg.closed)
    merged = records.merge(export.rows, AS_OF, cfg)
    return export, merged, rules.evaluate(merged, export, AS_OF, cfg)


class NotesTest(unittest.TestCase):
    def check(self, header, *lines):
        export, _, _ = run(header, *lines)
        self.assertEqual([(r.name, r.problem) for r in export.rows], [("Ann", None), ("Ben", None)])
        self.assertEqual(export.broken_lines, [])

    def test_note_in_middle_column(self):
        self.check(MIDDLE, 'Ann,ann@x.com,"one\ntwo",Cook,Mo,Offer Sent,2026-11-01,5',
                   'Ben,ben@x.com,ok,Cook,Mo,Offer Sent,2026-11-01,5')

    def test_note_in_last_column(self):
        self.check(LAST, 'Ann,ann@x.com,Cook,Mo,Offer Sent,2026-11-01,5,"one\ntwo"',
                   'Ben,ben@x.com,Cook,Mo,Offer Sent,2026-11-01,5,ok')

    def test_note_in_middle_column_with_last_cell_missing(self):
        self.check(MIDDLE, 'Ann,ann@x.com,"one\ntwo",Cook,Mo,Offer Sent,2026-11-01',
                   'Ben,ben@x.com,ok,Cook,Mo,Offer Sent,2026-11-01')


class ShapeTest(unittest.TestCase):
    def assert_malformed(self, line):
        export, _, result = run(HEADER, line)
        self.assertTrue(export.rows[0].problem, line)
        self.assertEqual([m.name for m in result.managers], ["Unassigned"])

    def test_missing_required_column(self):
        self.assert_malformed("Ann,ann@x.com,Cook,Mo,Offer Sent")

    def test_comma_in_name_with_score_cell_left_off(self):
        self.assert_malformed("Smith, John,john@x.com,Cook,Mo,Offer Sent,2026-11-01")

    def test_comma_in_job_title(self):
        self.assert_malformed("Ann,ann@x.com,Tech, Senior,Mo,Offer Sent,2026-11-01,")

    def test_spare_empty_cell_with_blank_date_is_read(self):
        export, _, _ = run(HEADER, "Ann,ann@x.com,Cook,Mo,Offer Sent,,5,")
        self.assertIsNone(export.rows[0].problem)


class SharedEmailTest(unittest.TestCase):
    def test_different_names_are_never_merged(self):
        _, merged, result = run(HEADER,
                                "Ann,no@no.com,Cook,Mo,Offer Sent,2026-11-01,",
                                "Ben,no@no.com,Cook,Mo,New candidate,2026-11-30,")
        self.assertEqual(result.counts[rules.MERGED], 0)
        self.assertEqual([(r.row.name, r.row.status, r.shares, r.other_jobs) for r in merged],
                         [("Ann", "Offer Sent", ["Ben"], []), ("Ben", "New candidate", ["Ann"], [])])
        self.assertEqual(len(result.flagged), 2)

    def test_many_names_are_summarised(self):
        _, merged, _ = run(HEADER, *["P%d,no@no.com,Cook,Mo,Offer Sent,2026-11-01," % n for n in range(9)])
        self.assertEqual((len(merged[0].shares), merged[0].shares_more), (3, 5))


class DateColumnTest(unittest.TestCase):
    def test_last_updated_warns(self):
        _, _, result = run(HEADER.replace("Status Date", "last updated"))
        self.assertIn("Last Updated", result.notices[0])

    def test_status_date_is_preferred_and_silent(self):
        export, _, result = run(HEADER + ",Last Updated")
        self.assertEqual((export.date_header, result.notices), ("Status Date", []))


if __name__ == "__main__":
    unittest.main()
