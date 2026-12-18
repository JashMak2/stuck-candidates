"""The launcher: plain messages, and it only opens the folder on success.

    python3 -m unittest tests/test_launch.py -v
"""
import contextlib
import io
import re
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

    def test_cannot_open_advice_covers_onedrive_and_ampersand(self):
        _, text, _ = self.run_launcher([str(ROOT / "tests" / "data" / "nope.csv")])
        self.assertIn("Always keep on this device", text)
        self.assertIn("&", text)


class WindowsLauncherShapeTest(unittest.TestCase):
    """The .bat cannot run on this Mac, so these only check it is built the safe way."""

    def setUp(self):
        raw = (ROOT / "Windows - drag CSV here.bat").read_bytes()
        self.raw = raw
        self.lines = raw.decode("ascii").split("\r\n")  # fails if there is any non-ASCII

    def test_every_goto_has_its_label(self):
        labels = {l[1:].strip().lower() for l in self.lines if l.startswith(":") and not l.startswith("::")}
        targets = {w.lower() for l in self.lines for w in re.findall(r"goto (\w+)", l, re.I)}
        self.assertTrue(targets)
        self.assertEqual(targets - labels, set())

    def test_no_parenthesised_blocks(self):
        for line in self.lines:
            if line.startswith("rem") or line.startswith("echo"):
                continue
            self.assertFalse(line.rstrip().endswith("("), line)
            self.assertFalse(line.startswith(")"), line)

    def test_paths_are_quoted_and_arguments_passed_whole(self):
        text = "\n".join(self.lines)
        self.assertIn('pushd "%~dp0"', text)
        self.assertIn('echo "%~dp0"| find /i ".zip"', text)  # & or ( in the path must not break it
        self.assertIn("%PYCMD% launch.py %*", text)

    def test_exits_with_pythons_exit_code_not_popds(self):
        lines = [l for l in self.lines if l]
        self.assertEqual(lines[-1], "exit /b %EXITCODE%")
        self.assertLess(lines.index("popd"), len(lines) - 1)
        run = lines.index("%PYCMD% launch.py %*")
        self.assertEqual(lines[run + 1], 'set "EXITCODE=%errorlevel%"')  # read before anything else runs
        self.assertIn('set "EXITCODE=1"', lines)  # failure unless Python says otherwise
        self.assertLess(lines.index('set "EXITCODE=1"'), lines.index('pushd "%~dp0"'))
        self.assertEqual([l for l in lines if "EXITCODE" in l and "set" in l and l != 'set "EXITCODE=1"'],
                         ['set "EXITCODE=%errorlevel%"'])

    def test_each_python_problem_has_its_own_plain_message(self):
        text = "\n".join(self.lines)
        for expected in ("py -3 -c", "python -c", "9009", "Microsoft Store", "too old",
                         "inside a zip file", "Extract All", "the rest of the tool is missing"):
            self.assertIn(expected, text)
        self.assertEqual(text.count("launch.py %*"), 1)
        self.assertNotRegex(text, r"(?m)^python\s*$")  # never run the Store shortcut with no arguments


if __name__ == "__main__":
    unittest.main()
