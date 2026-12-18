"""What the double-click launchers run: pick a file, run, explain in plain words."""
import datetime
import os
import subprocess
import sys
import traceback
from pathlib import Path

import stuck_candidates
from stuck import config, reader, rules

HERE = Path(__file__).resolve().parent


def choose_file():
    """Show a file picker. Returns "" if nothing was chosen."""
    if sys.platform == "darwin":
        script = 'POSIX path of (choose file with prompt "Choose the applicant export (CSV file)")'
        done = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
        return done.stdout.rstrip("\n")
    try:
        import tkinter
        from tkinter import filedialog
        window = tkinter.Tk()
        window.withdraw()
        window.attributes("-topmost", True)
        path = filedialog.askopenfilename(title="Choose the applicant export (CSV file)",
                                          filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
        window.destroy()
        return path or ""
    except Exception:  # no window system, or Python installed without it
        print("The file picker could not open. Drag your CSV file onto the launcher instead.")
        return ""


def open_folder(folder):
    try:
        if sys.platform == "win32":
            os.startfile(str(folder))
        elif sys.platform == "darwin":
            subprocess.run(["open", str(folder)], check=False)
    except OSError:
        print("The folder did not open by itself. Open it from the location above.")


def advice(error):
    """What to do about a problem, in plain words."""
    text = str(error)
    if isinstance(error, config.ConfigError):
        return ("There is a mistake in the settings file, config.ini. Undo your last change to it "
                "and save, or ask your help contact (named in README.md).")
    if "Excel (.xlsx)" in text:
        return "Open the file in Excel, choose File > Save As, pick CSV UTF-8, and use the new file."
    if "is empty" in text:
        return "Download it again from your applicant system."
    if "Missing column" in text or "appears twice" in text:
        return ("This does not look like the applicant export, or a column was renamed. Export it "
                "again. If it still happens, send this message to your help contact (named in README.md).")
    if "Cannot open" in text:
        return ("Check the file is still there. If it is open in Excel, close it and try again. "
                "If it is on OneDrive, right-click it in File Explorer, choose Always keep on this "
                "device, wait for the green tick, and try again. If its name contains an & sign, "
                "rename it without the & and try again.")
    return ("Download the export again. If it still happens, send this message to your help contact "
            "(named in README.md).")


def summary(result, page, written):
    counts = result.counts
    lines = ["", "DONE.", ""]
    for warning in result.notices + result.warnings:
        lines.append("PLEASE NOTE: " + warning)
    if result.broken_lines:
        lines.append("PLEASE NOTE: some lines in the file are damaged. See the report.")
    lines += [
        "Rows read:          %d" % result.rows_read,
        "Stuck:              %d" % counts[rules.STUCK],
    ]
    nobody = sum(len(m.stuck) for m in result.managers if m.name == rules.UNASSIGNED)
    if nobody:
        lines.append("  1 has no hiring manager. It is only in the report, follow it up yourself."
                     if nobody == 1 else
                     "  %d have no hiring manager. They are only in the report, follow them up yourself."
                     % nobody)
    lines += [
        "Records to check:   %d" % len(result.flagged),
        "Problem rows:       %d" % counts[rules.PROBLEM],
        "",
        "Your results are in this folder:",
        "  %s" % page.parent,
        "",
        "Next: open report.html in that folder.",
    ]
    if written:
        lines.append("Then send each manager's email. The report has the buttons, or double-click these drafts:")
        lines += ["  " + path.name for _, path, _ in written]
        lines += ["No email address for %s in config.ini." % name
                  for name, _, has_address in written if not has_address]
    else:
        lines.append("There are no email drafts this time.")
    return "\n".join(lines)


def main(argv, out=HERE / "out", choose=choose_file, show=open_folder):
    try:
        if len(argv) > 1:
            print("Please use one file at a time. Drag just one CSV file onto the launcher.")
            return 1
        path = argv[0] if argv else choose()
        if not path:
            print("No file was chosen, so nothing was done.")
            return 1
        print("Reading %s ..." % Path(path).name)
        result, page, written = stuck_candidates.process(
            path, datetime.date.today(), HERE / "config.ini", out)
    except (config.ConfigError, reader.ReadError) as error:
        print("\nIT DID NOT WORK.\n\nProblem: %s\n\nWhat to do: %s" % (error, advice(error)))
        return 1
    except PermissionError:
        print("\nIT DID NOT WORK.\n\nWhat to do: close the CSV file and any open results, then try "
              "again. If it still happens, move this folder into Documents%s."
              % (", out of OneDrive" if "onedrive" in str(HERE).casefold() else ""))
        return 1
    except Exception:
        print("\nIT DID NOT WORK because of an unexpected problem.\n\nWhat to do: take a photo of "
              "this window and send it to your help contact (named in README.md).\n")
        traceback.print_exc()
        return 1
    print(summary(result, page, written))
    show(page.parent)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):  # a name the console cannot show must not crash the run
        sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
