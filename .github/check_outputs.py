"""CI helper. Exit 1 unless every run folder under out/ holds report.html and a .eml file.

    python .github/check_outputs.py [out_folder]   # default: out
    python .github/check_outputs.py --clean [out_folder]   # delete it first
"""
import shutil
import sys
from pathlib import Path

args = [a for a in sys.argv[1:] if a != "--clean"]
out = Path(args[0] if args else "out")
if "--clean" in sys.argv:
    shutil.rmtree(out, ignore_errors=True)
    sys.exit(0)

folders = [p for p in out.glob("*") if p.is_dir()] if out.is_dir() else []
if not folders:
    sys.exit("FAIL: no results folder was created under %s" % out)
for folder in folders:
    report = folder / "report.html"
    drafts = sorted(folder.glob("*.eml"))
    if not report.is_file() or report.stat().st_size == 0:
        sys.exit("FAIL: %s is missing or empty" % report)
    if not drafts:
        sys.exit("FAIL: no .eml drafts in %s" % folder)
    print("ok: %s has report.html and %d .eml file(s)" % (folder, len(drafts)))
