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
- The Windows launcher.
- Opening or sending a draft in Outlook.
- A copy of the folder that arrived by download or email, which macOS may block.
