"""The report's "Copy email" and "Open in email app" buttons, and the shared email text.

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

import stuck_candidates
from stuck import drafts, report

ROOT = Path(__file__).resolve().parent.parent
AS_OF = datetime.date(2026, 12, 1)


def run_sample(config_path=ROOT / "config.ini", csv=ROOT / "sample_export.csv"):
    temp = tempfile.TemporaryDirectory()
    out = Path(temp.name)
    result, page, written = stuck_candidates.process(csv, AS_OF, config_path, out)
    return temp, result, page, written


def boxes(page_text):
    return re.findall(r'<div class="mail">.*?</div>', page_text, re.S)


class ButtonTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = Path(tempfile.mkdtemp()) / "config.ini"
        text = (ROOT / "config.ini").read_text(encoding="utf-8")
        cls.config.write_text(text + "\nDana Wu = dana@example.com\n", encoding="utf-8")
        cls.temp, cls.result, cls.page, cls.written = run_sample(cls.config)
        cls.text = cls.page.read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()
        shutil.rmtree(cls.config.parent)

    def test_one_box_per_draft_and_eml_files_are_still_written(self):
        self.assertEqual(len(boxes(self.text)), len(self.written))
        self.assertTrue(self.written)
        for _, path, _ in self.written:
            self.assertTrue(path.is_file())

    def test_box_has_both_buttons_and_the_email_text(self):
        for box in boxes(self.text):
            self.assertIn('<button type="button" class="copy">Copy email</button>', box)
            self.assertIn(">Open in email app</a>", box)
            shown = html.unescape(re.search(r"<pre>(.*?)</pre>", box, re.S).group(1))
            self.assertRegex(shown, r"(?s)^To: .*\nSubject: Candidates needing action \(\d+\), as of 1 Dec 2026\n\nHi ")

    def test_copy_text_matches_the_eml_draft(self):
        by_name = drafts.compose_all(self.result, AS_OF, stuck_candidates.config.load(self.config))
        for name, (to, subject, body) in by_name.items():
            self.assertIn(html.escape("To: %s\nSubject: %s\n\n%s" % (to, subject, body)), self.text)
        self.assertEqual(by_name["Dana Wu"][0], "dana@example.com")

    def test_mailto_has_address_and_subject(self):
        links = [html.unescape(m) for m in re.findall(r'href="(mailto:[^"]*)"', self.text)]
        self.assertEqual(len(links), len(self.written))
        dana = [l for l in links if l.startswith("mailto:dana@example.com")]
        self.assertEqual(len(dana), 1)
        query = parse_qs(urlsplit(dana[0]).query)
        self.assertRegex(query["subject"][0], r"^Candidates needing action \(\d+\), as of 1 Dec 2026$")
        self.assertTrue(all(len(l) < 1800 for l in links))

    def test_long_email_says_to_use_copy(self):
        # the sample emails are all long
        for box in boxes(self.text):
            self.assertNotIn("&body=", box)
            self.assertIn("too long", box)
            self.assertIn("Use <b>Copy email</b>", box)

    def test_missing_address_says_so(self):
        mike = [b for b in boxes(self.text) if "Hi Mike," in b][0]
        self.assertIn("No address for this manager in config.ini", mike)
        self.assertIn('href="mailto:?subject=', mike)

    def test_page_has_a_working_copy_script_with_a_fallback(self):
        script = re.search(r"<script>(.*?)</script>", self.text, re.S).group(1)
        for part in ("navigator.clipboard", "execCommand('copy')", "failed()", "details"):
            self.assertIn(part, script)
        node = shutil.which("node")
        if node:
            path = Path(self.config.parent) / "x.js"
            path.write_text(script, encoding="utf-8")
            done = subprocess.run([node, "--check", str(path)], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)


class MailtoTest(unittest.TestCase):
    def test_short_body_is_included_with_windows_line_breaks(self):
        link, with_body = report.mailto("a@b.com", "Hi & bye", "line one\nline two")
        self.assertTrue(with_body)
        self.assertEqual(link, "mailto:a@b.com?subject=Hi%20%26%20bye&body=line%20one%0D%0Aline%20two")

    def test_limit_is_on_the_whole_link(self):
        link, with_body = report.mailto("a@b.com", "s", "x" * 1700)
        self.assertEqual((with_body, "body" in link), (True, True))
        self.assertLess(len(link), 1800)
        link, with_body = report.mailto("a@b.com", "s", "x" * 1800)
        self.assertEqual((with_body, link), (False, "mailto:a@b.com?subject=s"))

    def test_non_ascii_and_symbols_are_encoded(self):
        link, _ = report.mailto("", "Zoë 100%", "café <b>")
        self.assertEqual(unquote(link), "mailto:?subject=Zoë 100%&body=café <b>")
        self.assertNotRegex(link, r"[^\x00-\x7f ]|[ <>]")


class NoButtonsWithoutDraftsTest(unittest.TestCase):
    def test_render_without_messages_has_no_boxes(self):
        temp, result, page, _ = run_sample()
        self.addCleanup(temp.cleanup)
        self.assertEqual(boxes(report.render(result, AS_OF, "x.csv")), [])


if __name__ == "__main__":
    unittest.main()
