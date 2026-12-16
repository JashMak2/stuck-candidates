"""Line breaks inside a properly closed quoted field are legitimate.

    python3 -m unittest tests/test_multiline.py -v
"""
import datetime
import tempfile
import unittest
from pathlib import Path

from stuck import config, reader, records, rules

ROOT = Path(__file__).resolve().parent.parent
HEADER = "Candidate Name,Email,Job Title,Hiring Manager,Status,Status Date,Notes\n"
AS_OF = datetime.date(2026, 12, 1)


def run(body):
    cfg = config.load(ROOT / "config.ini")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "export.csv"
        path.write_bytes((HEADER + body).encode("utf-8"))
        export = reader.read(path)
    return export, rules.evaluate(records.merge(export.rows, AS_OF, cfg), export, AS_OF, cfg)


class MultilineTest(unittest.TestCase):
    def test_valid_multiline_note_is_not_flagged(self):
        export, result = run(
            'Ann Lee,ann@example.com,Cook,Mo,Offer Sent,2026-11-01,"Left voicemail\r\n'
            'Call back Friday, after 3\r\n\r\nSaid ""maybe"""\r\n'
            'Ben Kim,ben@example.com,Cook,Mo,Offer Sent,2026-11-01,ok\r\n')
        self.assertEqual(export.broken_lines, [])
        self.assertEqual([(r.line, r.name, r.problem) for r in export.rows],
                         [(2, "Ann Lee", None), (6, "Ben Kim", None)])
        self.assertEqual((result.rows_read, result.counts[rules.STUCK], result.counts[rules.PROBLEM]),
                         (2, 2, 0))

    def test_quote_that_never_closes_is_flagged_and_eats_nothing(self):
        export, _ = run('Ann Lee,ann@example.com,Cook,Mo,Offer Sent,2026-11-01,"never closed\n'
                        'Ben Kim,ben@example.com,Cook,Mo,Offer Sent,2026-11-01,ok\n')
        self.assertEqual(export.broken_lines, [2, 3])
        self.assertEqual([r.name for r in export.rows], ["Ann Lee", "Ben Kim"])

    def test_unclosed_quote_on_last_line_is_flagged(self):
        export, _ = run('Ann Lee,ann@example.com,Cook,Mo,Offer Sent,2026-11-01,"never closed')
        self.assertEqual(export.broken_lines, [2])

    def test_stray_quote_closed_by_a_later_quoted_field_is_flagged(self):
        export, _ = run('Ann Lee,ann@example.com,Cook,Mo,Offer Sent,2026-11-01,"never closed\n'
                        'Ben Kim,ben@example.com,Cook,Mo,Offer Sent,2026-11-01,"fine, thanks"\n')
        self.assertEqual(export.broken_lines, [2, 3])
        self.assertEqual([r.name for r in export.rows], ["Ann Lee", "Ben Kim"])


if __name__ == "__main__":
    unittest.main()
