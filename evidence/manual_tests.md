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

## Windows 11 virtual machine with new Outlook (17 Dec 2026)
Dry run by the project owner on a fresh Windows 11 VM with new Outlook. What was reported:

- **Copy email (the old combined button) was broken in practice.** A new Outlook email starts with
  the cursor in To, so pasting put the whole email into To, and Outlook turned every line into a
  bad address. Fixed by replacing it with a message-only copy, with separate address and subject
  buttons, and by never copying "To:" or "Subject:" lines.
- **Open in email app worked.** New Outlook opened a new email with To and Subject filled in and
  an empty body (so the body is no longer put in the link).
- **Double-clicking `Mike Torres.eml` worked.** New Outlook opened it as an editable draft with To,
  Subject and the full message, ready to send. It is now option A.
- Also found: the commented example in `config.ini` was copied with the `#` left in, so it was
  ignored. `[managers]` now has active lines to fill in.

Not reported, so not claimed: the launcher run on the VM, and the new option B steps (Copy message,
Copy address, Copy subject) after the redesign.

## Not tested
- The Windows launcher, including the hardening for spaces, `&`, OneDrive, missing `py`, the
  Microsoft Store Python shortcut and running from inside a zip. Only its structure is checked by
  automated tests; the batch commands themselves have never run.
- The report's copy buttons (**Copy message**, **Copy address**, **Copy subject**) in a real browser.
  The script was checked with a stand-in page in Node, not a browser.
- Classic Outlook and Outlook on the web: opening a `.eml` draft, and Open in email app.
- Sending a draft.
- A copy of the folder that arrived by download or email, which macOS may block.
