"""Run the tool on every file in tests/data/ and check it against tests/data/README.md.

    python3 -m unittest tests/test_files.py -v
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "tests" / "data"
AS_OF = "2026-12-01"
TIME_LIMIT = 30  # seconds
COUNTS = ("Stuck", "On track", "Closed", "Merged", "Problem")


def setUpModule():
    """large.csv is generated, not kept in git."""
    subprocess.run([sys.executable, str(ROOT / "tests" / "make_large.py")], check=True,
                   capture_output=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))


def readme_table():
    """{file name: [rows, stuck, on track, closed, merged, problem]} from the Summary table."""
    text = (DATA / "README.md").read_text(encoding="utf-8")
    found = re.findall(r"^\| (\S+\.csv) \|((?: \d+ \|){6})\s*$", text, re.M)
    return {name: [int(n) for n in re.findall(r"\d+", cells)] for name, cells in found}


# The README gives flags in its per-file sections; only this file has any.
FLAGGED = {"conflicting_statuses.csv": 7}


class FilesTest(unittest.TestCase):
    def run_tool(self, name):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
        done = subprocess.run(
            [sys.executable, "stuck_candidates.py", str(DATA / name),
             "--as-of", AS_OF, "--out", temp.name],
            cwd=ROOT, env=env, capture_output=True, encoding="utf-8", timeout=TIME_LIMIT)
        self.assertNotIn("Traceback", done.stderr)
        return done, Path(temp.name)

    def check_counts(self, name, expected, flagged):
        done, out = self.run_tool(name)
        self.assertEqual(done.returncode, 0, done.stderr)
        rows = re.search(r"^Rows read: (\d+)$", done.stdout, re.M)
        counts = [re.search(r"%s: (\d+)" % c, done.stdout) for c in COUNTS]
        flags = re.search(r"^Flagged for checking: (\d+)$", done.stdout, re.M)
        self.assertTrue(rows and flags and all(counts), "no counts in output:\n" + done.stdout)
        labels = ("Rows",) + COUNTS + ("Flagged",)
        actual = [int(m.group(1)) for m in [rows] + counts + [flags]]
        self.assertEqual(dict(zip(labels, actual)), dict(zip(labels, expected + [flagged])))
        return done, out

    def test_every_data_file_has_an_expectation(self):
        covered = set(readme_table()) | {"empty.csv", "large.csv"}
        self.assertEqual({p.name for p in DATA.glob("*.csv")}, covered)

    def test_empty(self):
        done, out = self.run_tool("empty.csv")
        self.assertNotEqual(done.returncode, 0, "exit 0 for an empty file:\n" + done.stdout)
        self.assertRegex(done.stderr.lower(), "empty|header")
        self.assertEqual([p.name for p in out.rglob("*") if p.suffix in (".html", ".eml")], [])

    def test_header_only(self):
        done, out = self.check_counts("header_only.csv", readme_table()["header_only.csv"], 0)
        self.assertIn("no candidate", done.stdout.lower())
        self.assertEqual(list(out.rglob("*.eml")), [])

    def test_large(self):
        e = json.loads((DATA / "large.expected.json").read_text(encoding="utf-8"))
        self.assertEqual(e["as_of"], AS_OF, "regenerate large.csv with --as-of " + AS_OF)
        keys = ("rows", "stuck", "on_track", "closed", "merged", "problem")
        self.check_counts("large.csv", [e[k] for k in keys], e["flagged"])


def _add_table_test(name):
    def test(self):
        self.check_counts(name, readme_table()[name], FLAGGED.get(name, 0))
    setattr(FilesTest, "test_" + name[:-len(".csv")], test)


for _name in readme_table():
    if _name != "header_only.csv":
        _add_table_test(_name)


if __name__ == "__main__":
    unittest.main()
