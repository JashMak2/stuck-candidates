# Manual tests

## Mac launcher, double-clicked in Finder (16 Dec 2026)
Done by hand by the project owner, using `sample_export.csv`.

- Double-clicked `Mac - double-click me.command` in Finder.
- The file picker opened and the sample was picked.
- The output was correct: 47 rows read, 40 stuck (10 with no hiring manager), 2 records to check,
  0 problem rows.

Screenshot of the window after the run: [mac_launcher_run.png](mac_launcher_run.png).
It shows the result, not the file picker.
Edited afterwards to remove the computer username: the top lines are cropped and part of the
results folder path is blacked out.

## Not tested
- The Windows launcher, including the hardening for spaces, `&`, OneDrive, missing `py`, the
  Microsoft Store Python shortcut and running from inside a zip. Only its structure is checked by
  automated tests; the batch commands themselves have never run.
- The report's **Copy email** and **Open in email app** buttons in a real browser and mail program.
  The copy script was checked with a stand-in page in Node, not a browser.
- Opening or sending a draft in Outlook.
- A copy of the folder that arrived by download or email, which macOS may block.
