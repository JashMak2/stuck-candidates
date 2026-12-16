# Stuck candidates

Takes the weekly applicant export (CSV) and makes:
- `report.html`: everything, for the office manager
- one `.eml` email draft per hiring manager

It sends nothing. The rules are in [DEFINITION.md](DEFINITION.md).

## 1. Install Python (once)

**Windows**
1. Go to https://www.python.org/downloads/ and download the latest Python for Windows.
2. Open the downloaded file. If there is a box **"Add python.exe to PATH"**, tick it.
3. Click **Install Now** and wait for it to finish.
4. Open the Start menu, type `cmd`, press Enter. Type `py --version` and press Enter.
   You should see `Python 3.` followed by numbers. If not, try `python --version`.

**Mac**
1. Go to https://www.python.org/downloads/ and download the latest Python for macOS.
2. Open the downloaded file and click through the installer.
3. Open **Terminal** (press Command+Space, type `terminal`, press Enter).
   Type `python3 --version` and press Enter. You should see `Python 3.` followed by numbers.

Nothing else needs installing. If your computer blocks the installer, ask whoever manages it.

## 2. First time only: set up the folder
Put this whole folder somewhere easy to find, such as Documents. If it came as a zip, unzip it first.

## First time only: add your managers' email addresses
**Do this before your first run.** Without it, every draft has an empty "To" line.

1. Open `config.ini` in Notepad (Windows) or TextEdit (Mac).
2. Go to the `[managers]` section at the bottom.
3. Add one line for each hiring manager. Write the name exactly as it appears in the export, then
   `=`, then their email. Do not start the line with `#`, which makes it an ignored note.

       [managers]
       Dana Wu = dana@yourcompany.com
       Mike Torres = mike@yourcompany.com

4. Save the file.

After your next run, the terminal says `(no email address in config.ini)` next to any manager
still missing. Add a line when a new hiring manager joins.

## 3. Each week
1. Save the applicant export as a CSV file (not .xlsx: in Excel use File > Save As > CSV).
2. Open a terminal in this folder:
   - **Windows:** open the folder, click the address bar, type `cmd`, press Enter.
   - **Mac:** open Terminal, type `cd ` (with a space), drag this folder onto the window, press Enter.
3. Type the command below with a space at the end, drag the CSV file onto the window, then press Enter.
   - Windows: `py stuck_candidates.py `
   - Mac: `python3 stuck_candidates.py `
4. Open the new folder under `out`, named with today's date. Running again the same day makes a
   second folder (`-2`), so use the newest one.
5. Read `report.html` first. Deal with the **Unassigned** list and problem rows yourself.
6. Open each `.eml` file, check it, and send it.

### If a draft does not open as an editable email
This depends on the Outlook version. Test one draft before relying on it. If it opens read-only,
choose **Forward** (and remove "FW:" from the subject), or copy the text into a new email.

The files in `out` contain applicant names and emails. Delete old folders when you no longer need them.

## Counting from another date
`--as-of 2026-12-01` counts days up to that date instead of today. You will see a warning if the
export looks old.

## Changing the limits
Edit `config.ini`:
- `[limits]`: days allowed in each status. Stuck means **more than** that number. Keep the lines in
  hiring-stage order.
- `[closed]`: finished statuses.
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

## Known limits
- **Two matching quote typos.** If a note starts with a stray quote and a later row's note ends
  with one, it looks exactly like a valid multi-line note. The rows between are absorbed into it
  with no warning. Compare "Rows read" with the row count in your applicant system.
- **A value missing from the middle of a row** (not left empty, but with its comma gone) can shift
  later columns without being noticed.
- **A placeholder email that is not listed** in `placeholder_emails` flags everyone who shares it.
  Add it to the list in `config.ini`.

## Sample run
`python3 stuck_candidates.py sample_export.csv --as-of 2026-12-01`
should match `tests/expected_sample.md`.
