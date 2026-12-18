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
5. **Send the emails.** In report.html, each hiring manager has a box with two options.
   - **Option A (fastest): open the ready draft.** Double-click the manager's `.eml` file in the
     results folder (or click **Open the ready draft** in the report). It opens as a draft with
     To, subject and message already filled in. Check it and click Send. If it opens read-only in
     your Outlook, use option B.
   - **Option B (works in any mail app):**
     1. Click **Open in email app**. A new email opens with the address and subject filled in.
     2. Click **Copy message**, click in the **message area** of the new email, then paste.
        Do not paste into To or Subject.
   - If **Open in email app** does nothing, start a new email yourself. Click **Copy address**,
     click in To, and paste. Click **Copy subject**, click in Subject, and paste.
   - If a copy button says it could not copy, the text is selected: press Ctrl+C, then paste.

   If a draft has no address, there is no **Copy address** button. Type the manager's address in
   To, or fill in `config.ini` (setup section 3). If you open a `.eml` and it will not let you edit
   or send, choose **Forward**, **type the manager's email address in To**, and remove "FW:" from
   the subject, or use option B.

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
| "you opened this from inside a zip file" | Close the window. Right-click the zip, choose Extract All, and open the launcher from the new folder. |
| "Python is not installed" and Windows opened the Microsoft Store | Close the Store. That is only a shortcut. Ask your help contact to install Python from python.org. |
| "the Python on this computer is too old" | Ask your help contact to install a newer Python (3.8 or newer). |
| "Windows could not open the folder this file is in" | Move the whole tool folder into Documents and try again. |
| "Windows protected your PC" | Click **More info**, then **Run anyway**. Windows shows this the first time you run a file that came from the internet or an email. It only appears once. |
| "Check the file is still there" and the file is on OneDrive | Right-click the file in File Explorer, choose **Always keep on this device**, wait for the green tick, then try again. |
| The file name has an `&` in it and nothing works | Rename the file without the `&`. |
| "export may be old" | Check you picked this week's file. |
| "file may use day/month" | Ask your help contact before sending: days could be wrong. |
| "unexpected problem" | Take a photo of the window and send it to your help contact. |
| "close the CSV file and any open results" | Close the file in Excel and any open report or draft, then try again. If it still happens, move the tool's folder into Documents. |
| A message from IT or Windows saying the file or program is blocked by your administrator or policy, or you cannot install Python | Your IT team has locked the computer. Ask IT to install Python from python.org, or to allow the `.bat` file. Or ask your help contact to run the tool on their computer with your CSV and email you the results folder (zip it first). Do not email the CSV or results to anyone outside your company: they contain applicant names and emails. |
| Windows says "Windows cannot access the specified device, path, or file", or the window closes straight away and nothing happens | Same as the row above. If the folder is a downloaded zip, also unblock it (setup section 2). |
| The computer blocks the file from opening | See "Windows protected your PC" above, or unblock the zip (setup section 2). If that does not help, ask whoever manages your computer. |

# For whoever sets it up

**Help contact: ____** (fill this in when you set it up)

**What has been tested.**
- **Mac:** the launcher was double-clicked by hand in Finder and run on the sample file.
- **Windows 11 (a fresh virtual machine user with no Python), new Outlook**, from the GitHub zip:
  - Downloaded the zip, unblocked it in Properties, extracted it.
  - Before Python was installed, dragging the CSV onto the launcher showed the plain "Python is not
    installed" message with what to do.
  - Installed Python from python.org following this README, through the Python install manager.
    No mismatches with the README were found.
  - With `Mike Torres =` filled in and `Dana Wu =` left empty, the summary window named Dana Wu as
    having no email address.
  - **Option A:** double-clicking `Mike Torres.eml` opened an editable draft in new Outlook with
    To, Subject and message filled in. It was sent and arrived in the inbox.
  - **Option B:** **Open in email app** filled in To and Subject, **Copy message** pasted only the
    body into the message area. It was sent and arrived in the inbox.
- **Not tested:** classic Outlook and Outlook on the web. **Copy address** and **Copy subject**.
  The launcher's other Windows cases: a path with `&`, OneDrive, `py` missing but `python`
  present, the Microsoft Store Python shortcut, Python too old, running from inside a zip, and
  "Windows protected your PC".

Details are in [evidence/manual_tests.md](evidence/manual_tests.md). Before relying on it, do one
full run on the office manager's computer and send one real draft.

## 1. Install Python
The tool needs Python 3.8 or newer. Nothing else. Get it from https://www.python.org/downloads/
and run the installer. **If you're unsure, ask whoever manages your computer.**
Python from python.org now installs through the Python install manager. To uninstall Python later,
remove Python first and the Python install manager last.

## 2. Put the folder in place
If it came as a zip, extract it first. On Windows, right-click the zip and choose **Extract All**.
Do not run it from inside the zip. Put the folder somewhere easy to find, such as Documents.

**Unblock the zip first.** A zip that came by download or email is marked by Windows as coming from
the internet, and everything extracted from it inherits that mark. To avoid warnings later:
right-click the zip, choose **Properties**, tick **Unblock** at the bottom of the General tab
(it is only there for blocked files), click **OK**, and only then **Extract All**.

**If Windows still shows "Windows protected your PC"** when you first run the launcher, click
**More info**, then **Run anyway**. It only asks once per file.

## 3. Add the managers' email addresses
**Do this before the first real run**, or every draft has an empty "To" line, and the launcher will say which managers have no address.

1. Open `config.ini` in Notepad (Windows) or TextEdit (Mac).
2. Go to `[managers]` at the bottom. There is one line per hiring manager, with the name exactly
   as it appears in the export. **Type the email address after the `=` sign.** Do not put `#` at
   the start of a line: that turns it into a note and it is ignored.

       [managers]
       Dana Wu = dana@yourcompany.com
       Mike Torres = mike@yourcompany.com

   To add a manager, copy one of the lines and change the name. A line with nothing after the `=`
   means no address: the draft is still made, and the launcher says "No email address for ... in
   config.ini."
3. **Save the file.**

## 4. Check it works
Use `sample_export.csv` with the launcher. It should finish with "DONE" and open a results folder.
Open report.html and try option A and option B for one manager.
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
These cannot run the Windows launcher or a mail program. They check the report's email buttons
(text, `mailto:` links and copy script) and the launcher file's structure only.

The rules are in [DEFINITION.md](DEFINITION.md). A run of the sample with `--as-of 2026-12-01`
should match `tests/expected_sample.md`.

## Known limits
- **Windows drag and drop:** Windows only puts quotes round a dragged file's path when it has a
  space in it. A file name with an `&` and no spaces is cut in two by Windows before the launcher
  sees it, so it cannot be fixed here. Rename the file, or double-click the launcher and pick the
  file. Paths with spaces, brackets and `&` with spaces are fine.
- **Windows launcher:** it checks for `py`, then `python`, and tells apart "no Python" (including
  the Microsoft Store shortcut), "Python too old", "opened from inside a zip" and "folder cannot be
  opened". None of this has been run on Windows.
- **OneDrive:** a tool folder or export on OneDrive works, but a file that is online-only has to
  download first. If the tool cannot open it, set it to **Always keep on this device**.
- **Two matching quote typos.** If a note starts with a stray quote and a later row's note ends
  with one, it looks exactly like a valid multi-line note. The rows between are absorbed into it
  with no warning. Compare "Rows read" with the row count in your applicant system.
- **A value missing from the middle of a row** (not left empty, but with its comma gone) can shift
  later columns without being noticed.
- **A placeholder email that is not listed** in `placeholder_emails` flags everyone who shares it.
  Add it to the list in `config.ini`.
