# Stuck candidates

Turns the weekly applicant export into a list of candidates who are waiting too long, with an email
draft for each hiring manager. **It never sends anything.** You check each draft and send it.

# For the office manager

## Each week
1. **Get the export as a CSV file.** Download it from your applicant system. If you only have it
   open in Excel, choose **File > Save As** and pick **CSV UTF-8**.
2. **Start the tool.**
   - **Windows:** drag the CSV file onto **Windows - drag CSV here**. You can also double-click it
     and pick the file.
   - **Mac:** double-click **Mac - double-click me** and pick the file.
3. **Read the window.** It says what it found, then opens the results folder.
   Press any key to close it.
4. **Open report.html** in the results folder.
5. **Send the drafts.** Open each file ending in `.eml`, check it, and send it. If it will not let
   you edit or send, choose **Forward**, **type the manager's email address in To**, and remove "FW:" from the
   subject.

## Where the results are
In the **out** folder, inside the tool's folder. Each run makes a new folder named with the date,
year first, such as `2026-12-16`. **The newest is the one with the highest date.** If you ran it
more than once that day, you will also see `2026-12-16-2`, `-3` and so on: use the highest number.

The results contain applicant names and emails. Delete old folders when you no longer need them.

## What the words mean
| Word | Meaning |
|---|---|
| **Rows read** | Lines of applicant data found in the file. |
| **Stuck** | Waiting longer than allowed, or has no readable date. |
| **On track** | Still in progress and not waiting too long yet. |
| **Closed** | Rejected, hired or withdrawn. Nothing to do. |
| **Unassigned** | The export names no hiring manager, so no draft is made. Follow these up yourself. |
| **Records to check** | The export disagrees with itself, or people with different names share an email. These may also be Stuck. |
| **Merged** | The same person and job appeared more than once, and was counted as one. |
| **Problem** | A line that could not be judged, such as a blank or unfamiliar status. Fix it in your applicant system. |

## If something goes wrong
Your **help contact** is named at the top of the setup section below.

| Message you see | What to do |
|---|---|
| "Excel (.xlsx) file, not a CSV" | In Excel, File > Save As > CSV UTF-8. Use the new file. |
| "is empty: there is no header row" | Download the export again. |
| "Missing column(s)" | Check you picked the applicant export. If you did, ask your help contact. |
| "No file was chosen" | Start again and pick the file. |
| "Please use one file at a time" | Drag only one file. |
| "mistake in the settings file" | Undo your last change to config.ini and save, or ask your help contact. |
| "Python is not installed" | Ask your help contact, or whoever manages your computer. |
| "the rest of the tool is missing" | Unzip the whole folder first (Windows: right-click, Extract All). |
| "export may be old" | Check you picked this week's file. |
| "file may use day/month" | Ask your help contact before sending: days could be wrong. |
| "unexpected problem" | Take a photo of the window and send it to your help contact. |
| "close the CSV file and any open results" | Close the file in Excel and any open report or draft, then try again. If it still happens, move the tool's folder into Documents. |
| The computer blocks the file from opening | Ask whoever manages your computer. |

# For whoever sets it up

**Help contact: ____** (fill this in when you set it up)

**Tested on a Mac only. Windows and Outlook are untested.** On the Mac, the launcher was also
double-clicked by hand in Finder and run on the sample file (see
[evidence/manual_tests.md](evidence/manual_tests.md)). Try one full run and one draft on the office
manager's computer before relying on it.

## 1. Install Python
The tool needs Python 3.8 or newer. Nothing else. Get it from https://www.python.org/downloads/
and run the installer. **If you're unsure, ask whoever manages your computer.**

## 2. Put the folder in place
If it came as a zip, extract it first. On Windows, right-click the zip and choose **Extract All**.
Do not run it from inside the zip. Put the folder somewhere easy to find, such as Documents.

## 3. Add the managers' email addresses
**Do this before the first real run**, or every draft has an empty "To" line.

1. Open `config.ini` in Notepad (Windows) or TextEdit (Mac).
2. Under `[managers]` at the bottom, add one line per hiring manager, with the name exactly as it
   appears in the export. **Do not put `#` at the start**: that turns the line into a note.

       [managers]
       Dana Wu = dana@yourcompany.com
       Mike Torres = mike@yourcompany.com

3. **Save the file.**

## 4. Check it works
Use `sample_export.csv` with the launcher. It should finish with "DONE" and open a results folder.
It will say the export may be old, which is expected for the sample. **Delete that results folder
afterwards** so nobody sends the sample drafts.

## Settings
All in `config.ini`.
- `[limits]`: days allowed in each status. Stuck means **more than** that number. Keep the lines in
  hiring-stage order.
- `[closed]`: finished statuses.
- `stale_export_days`: warn when the newest date in the export is older than this.
- `future_interview_days`: how far ahead an Interview Scheduled date may be.
- `placeholder_emails`: what people type when there is no email. Treated as blank.
- `slash_dates`: `mdy` if `11/12/2026` means November 12, `dmy` if it means 11 December.

## Columns
Column order does not matter, capitals do not matter, and other columns are ignored. The header
row must start in the first 5 lines.

| Needed | Accepted column names |
|---|---|
| Name | `Candidate Name`, `Name`, `Candidate` |
| Email | `Email` |
| Job | `Job Title` |
| Manager | `Hiring Manager`, `Manager` |
| Status | `Status`, `Stage` |
| Date | `Status Date`, `Last Updated` |

If both names for a column are present, the first one listed is used. `Last Updated` gives a
warning, because it may reset on any edit and make days stuck too low.

## Running from a terminal
`python3 stuck_candidates.py export.csv` (Windows: `py stuck_candidates.py export.csv`).
Add `--as-of 2026-12-01` to count days up to another date.

## Tests
On a Mac, in this folder: `python3 -m unittest tests/test_*.py`

The rules are in [DEFINITION.md](DEFINITION.md). A run of the sample with `--as-of 2026-12-01`
should match `tests/expected_sample.md`.

## Known limits
- **Windows drag and drop:** a file name containing `&` and no spaces will not open. Rename it, or
  double-click the launcher and pick the file.
- **Two matching quote typos.** If a note starts with a stray quote and a later row's note ends
  with one, it looks exactly like a valid multi-line note. The rows between are absorbed into it
  with no warning. Compare "Rows read" with the row count in your applicant system.
- **A value missing from the middle of a row** (not left empty, but with its comma gone) can shift
  later columns without being noticed.
- **A placeholder email that is not listed** in `placeholder_emails` flags everyone who shares it.
  Add it to the list in `config.ini`.
