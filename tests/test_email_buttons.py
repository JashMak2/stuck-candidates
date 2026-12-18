"""The report's email boxes (Option A: ready draft, Option B: open + copy message), the shared
email text, and the [managers] lines in config.ini.

    python3 -m unittest tests/test_email_buttons.py -v
"""
import datetime
import html
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import launch
import stuck_candidates
from stuck import config, drafts, report

ROOT = Path(__file__).resolve().parent.parent
AS_OF = datetime.date(2026, 12, 1)


def run_sample(config_path=ROOT / "config.ini", csv=ROOT / "sample_export.csv"):
    temp = tempfile.TemporaryDirectory()
    result, page, written = stuck_candidates.process(csv, AS_OF, config_path, Path(temp.name))
    return temp, result, page, written


def boxes(page_text):
    return re.findall(r'<div class="mail">.*?</details></div>', page_text, re.S)


def pasteable(box):
    """Everything a button can copy: [data-text] elements and nothing else."""
    return [html.unescape(m) for m in re.findall(r'data-text="[a-z]+">(.*?)</(?:pre|b|span)>', box, re.S)]


class BoxTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = Path(tempfile.mkdtemp()) / "config.ini"
        text = (ROOT / "config.ini").read_text(encoding="utf-8")
        cls.config.write_text(text.replace("Dana Wu =", "Dana Wu = dana@example.com"), encoding="utf-8")
        cls.temp, cls.result, cls.page, cls.written = run_sample(cls.config)
        cls.text = cls.page.read_text(encoding="utf-8")
        cls.boxes = boxes(cls.text)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()
        shutil.rmtree(cls.config.parent)

    def box_for(self, name):
        return [b for b in self.boxes if "Hi %s," % name in b][0]

    def test_one_box_per_draft_and_eml_files_are_written(self):
        self.assertEqual(len(self.boxes), len(self.written))
        self.assertTrue(self.written)
        for _, path, _ in self.written:
            self.assertTrue(path.is_file())

    def test_option_a_comes_first_and_links_to_the_eml_file(self):
        for (name, path, _), box in zip(self.written, self.boxes):
            self.assertLess(box.index("Option A"), box.index("Option B"))
            self.assertIn('href="%s"' % path.name.replace(" ", "%20"), box)
            self.assertIn("<b>%s</b>" % path.name, box)
            self.assertIn("worked in new Outlook on Windows 11", box)
            self.assertIn("opens read-only in your Outlook, use option B", box)

    def test_option_b_has_two_steps_in_order(self):
        for box in self.boxes:
            b = box[box.index("Option B"):]
            self.assertLess(b.index("Open in email app"), b.index("Copy message"))
            self.assertIn("click in the message area of the new email, then paste", b)

    def test_backup_buttons(self):
        dana, mike = self.box_for("Dana"), self.box_for("Mike")
        for box in (dana, mike):
            self.assertIn('data-what="subject">Copy subject', box)
        self.assertIn('data-what="address">Copy address', dana)
        self.assertNotIn("Copy address", mike)  # nothing to copy

    def test_there_is_no_combined_copy_button(self):
        self.assertEqual(sorted(set(re.findall(r'data-what="(\w+)"', self.text))), ["address", "body", "subject"])
        self.assertNotIn("Copy email", self.text)

    def test_nothing_pasteable_has_to_or_subject_lines(self):
        for box in self.boxes:
            things = pasteable(box)
            self.assertEqual(len(things), 3 if "Copy address" in box else 2)
            for thing in things:
                self.assertNotRegex(thing, r"(?im)^\s*(to|subject)\s*:")
        body = pasteable(self.box_for("Dana"))
        self.assertTrue(any(t.startswith("Hi Dana,") for t in body))

    def test_what_is_copied_matches_the_eml_draft(self):
        by_name = drafts.compose_all(self.result, AS_OF, config.load(self.config))
        for name, (to, subject, body) in by_name.items():
            self.assertIn(html.escape(body), self.text)
        self.assertEqual(by_name["Dana Wu"][0], "dana@example.com")

    def test_mailto_has_only_address_and_subject(self):
        links = [html.unescape(m) for m in re.findall(r'href="(mailto:[^"]*)"', self.text)]
        self.assertEqual(len(links), len(self.written))
        dana = [l for l in links if l.startswith("mailto:dana@example.com")]
        self.assertEqual(len(dana), 1)
        self.assertEqual(list(parse_qs(urlsplit(dana[0]).query)), ["subject"])
        self.assertRegex(parse_qs(urlsplit(dana[0]).query)["subject"][0],
                         r"^Candidates needing action \(\d+\), as of 1 Dec 2026$")
        self.assertTrue(all("body" not in l for l in links))

    def test_missing_address_is_said_in_step_one(self):
        mike = self.box_for("Mike")
        self.assertIn("There is no address for Mike Torres in config.ini", mike)
        self.assertIn('href="mailto:?subject=', mike)

    def test_script_has_a_fallback_and_parses(self):
        script = re.search(r"<script>(.*?)</script>", self.text, re.S).group(1)
        for part in ("navigator.clipboard", "execCommand('copy')", "failed()", "data-what"):
            self.assertIn(part, script)
        if shutil.which("node"):
            path = self.config.parent / "x.js"
            path.write_text(script, encoding="utf-8")
            done = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)


class MailtoTest(unittest.TestCase):
    def test_encoding(self):
        self.assertEqual(report.mailto("a@b.com", "Hi & bye"), "mailto:a@b.com?subject=Hi%20%26%20bye")

    def test_non_ascii_and_symbols_are_encoded(self):
        link = report.mailto("", "Zoë 100%")
        self.assertEqual(unquote(link), "mailto:?subject=Zoë 100%")
        self.assertNotRegex(link, r"[^\x00-\x7f ]|[ <>]")


class ConfigManagersTest(unittest.TestCase):
    def test_shipped_config_has_active_lines_and_no_address(self):
        text = (ROOT / "config.ini").read_text(encoding="utf-8")
        lines = text[text.index("[managers]"):].splitlines()
        self.assertIn("Dana Wu =", lines)
        self.assertIn("Mike Torres =", lines)
        self.assertEqual(config.load(ROOT / "config.ini").emails, {})  # blank means no address, not an error

    def test_filled_in_line_is_used_and_names_ignore_case(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "config.ini"
            text = (ROOT / "config.ini").read_text(encoding="utf-8")
            path.write_text(text.replace("Mike Torres =", "mike torres = mike@example.com"), encoding="utf-8")
            self.assertEqual(config.load(path).emails, {"mike torres": "mike@example.com"})

    def test_no_address_is_named_in_the_summary_window(self):
        temp, result, page, written = run_sample()
        self.addCleanup(temp.cleanup)
        text = launch.summary(result, page, written)
        for name, _, has_address in written:
            self.assertEqual("No email address for %s in config.ini." % name in text, not has_address)
        self.assertIn("No email address for Mike Torres in config.ini.", text)
        self.assertNotIn("type it in", text)


class NoBoxesWithoutDraftsTest(unittest.TestCase):
    def test_render_without_messages_has_no_boxes(self):
        temp, result, page, _ = run_sample()
        self.addCleanup(temp.cleanup)
        self.assertEqual(boxes(report.render(result, AS_OF, "x.csv")), [])


if __name__ == "__main__":
    unittest.main()
