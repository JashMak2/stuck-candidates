"""The launcher: plain messages, and it only opens the folder on success.

    python3 -m unittest tests/test_launch.py -v
"""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import launch

ROOT = Path(__file__).resolve().parent.parent


class LaunchTest(unittest.TestCase):
    def run_launcher(self, argv, chosen=""):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        opened, text = [], io.StringIO()
        with contextlib.redirect_stdout(text), contextlib.redirect_stderr(text):
            code = launch.main(argv, out=Path(temp.name), choose=lambda: chosen, show=opened.append)
        return code, text.getvalue(), opened

    def test_dragged_file(self):
        code, text, opened = self.run_launcher([str(ROOT / "sample_export.csv")])
        self.assertEqual((code, len(opened)), (0, 1), text)
        self.assertIn("Rows read:          47", text)
        self.assertIn(str(opened[0]), text)
        self.assertTrue((opened[0] / "report.html").is_file())

    def test_picked_file(self):
        code, _, opened = self.run_launcher([], chosen=str(ROOT / "sample_export.csv"))
        self.assertEqual((code, len(opened)), (0, 1))

    def test_errors_say_what_to_do(self):
        data = ROOT / "tests" / "data"
        for argv, expected in (([], "No file was chosen"), (["a", "b"], "one file at a time"),
                               ([str(data / "empty.csv")], "Download it again"),
                               ([str(data / "review" / "export.xlsx")], "CSV UTF-8"),
                               ([str(data / "nope.csv")], "still there")):
            with self.subTest(expected):
                code, text, opened = self.run_launcher(argv)
                self.assertEqual((code, opened), (1, []))
                self.assertIn(expected, text)
                self.assertNotIn("Traceback", text)

    def test_says_who_has_no_manager(self):
        _, text, _ = self.run_launcher([str(ROOT / "sample_export.csv")])
        self.assertRegex(text, r"\n  \d+ have no hiring manager. They are only in the report")

    def test_empty_file_is_reported_once_by_name(self):
        _, text, _ = self.run_launcher([str(ROOT / "tests" / "data" / "empty.csv")])
        self.assertEqual(text.count("is empty"), 1)
        self.assertNotIn(str(ROOT), text)

    def test_windows_launcher_has_windows_line_endings(self):
        data = (ROOT / "Windows - drag CSV here.bat").read_bytes()
        self.assertEqual(data.count(b"\n"), data.count(b"\r\n"))


if __name__ == "__main__":
    unittest.main()
