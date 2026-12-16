"""Multi-line notes, short and shifted rows, shared emails and the date column.

    python3 -m unittest tests/test_followups.py -v
"""
import datetime
import tempfile
import unittest
from pathlib import Path

from stuck import config, drafts, reader, records, report, rules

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


class PlaceholderTest(unittest.TestCase):
    def test_placeholders_are_treated_as_blank(self):
        cfg = config.load(ROOT / "config.ini")
        rows = ["%s,%s,Cook,Mo,Offer Sent,2026-11-01,5," % (name, email)
                for email in ("noemail@noemail.com", "NONE@none.com", "n/a", "NA", "none")
                for name in ("Ann", "Ann", "Ben")]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "export.csv"
            path.write_text("\n".join([HEADER] + rows), encoding="utf-8")
            export = reader.read(path, placeholders=cfg.placeholders)
        merged = records.merge(export.rows, AS_OF, cfg)
        self.assertEqual((len(merged), [r for r in merged if r.flagged]), (15, []))
        self.assertEqual({r.row.problem for r in merged}, {None})


class DraftTest(unittest.TestCase):
    def test_greeting_summary_and_date_style(self):
        _, _, result = run(HEADER, "Kai Brown,k@x.com,Cook,Mike Torres,Offer Sent,2026-11-11,5")
        text = drafts.body(result.managers[0], AS_OF, result.warnings)
        self.assertTrue(text.startswith("Hi Mike,\n\n1 stuck, 0 records to check. Longest wait: 20 days (Kai Brown)."))
        self.assertIn("as of 1 Dec 2026.", text)
        self.assertNotRegex(text, r"\d{4}-\d\d-\d\d")


class CountsAgreeTest(unittest.TestCase):
    def test_a_stuck_flagged_record_is_counted_everywhere(self):
        _, _, result = run(HEADER,
                           "Ann,ann@x.com,Cook,Mo,Offer Sent,2026-11-01,",
                           "Ann,ann@x.com,Cook,Mo,New candidate,2026-11-10,")
        mo = result.managers[0]
        self.assertEqual((len(mo.stuck), len(mo.flagged), len(result.flagged)), (1, 1, 1))
        text = drafts.body(mo, AS_OF, result.warnings)
        self.assertIn("1 stuck, 1 record to check.", text)
        self.assertIn("RECORDS TO CHECK (1)", text)
        self.assertIn("- Ann, Cook: see STUCK", text)
        page = report.render(result, AS_OF, "export.csv")
        self.assertIn("<h3>Records to check (1)</h3>", page)
        self.assertIn("Flagged: records to check (1)", page)


class DateColumnTest(unittest.TestCase):
    def test_last_updated_warns(self):
        _, _, result = run(HEADER.replace("Status Date", "last updated"))
        self.assertIn("Last Updated", result.notices[0])

    def test_status_date_is_preferred_and_silent(self):
        export, _, result = run(HEADER + ",Last Updated")
        self.assertEqual((export.date_header, result.notices), ("Status Date", []))


if __name__ == "__main__":
    unittest.main()
