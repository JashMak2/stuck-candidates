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

That run did not report on the launcher or on the redesigned option B. The next section does.

## Windows 11 virtual machine, from scratch (17 Dec 2026)
Recorded by the project owner on a fresh Windows 11 VM user with no Python, with new Outlook.

1. Downloaded the zip from GitHub, unblocked it in Properties, extracted it.
2. Before Python was installed, dragged the CSV onto the launcher. It showed the plain "Python is not
   installed" message with what to do.
3. Installed Python from python.org following the README, through the Python install manager.
   README mismatches: none.
4. Filled in `Mike Torres =` in `config.ini` and left `Dana Wu =` empty. The summary window named
   Dana Wu as having no email address.
5. **Option A:** double-clicking `Mike Torres.eml` opened it in new Outlook as an editable draft
   with To, Subject and body filled in. It was sent.
6. **Option B:** **Open in email app** filled in To and Subject. **Copy message** pasted only the
   body into the message area. It was sent.
7. Both emails arrived in the inbox.

## Not tested
- Classic Outlook and Outlook on the web: opening a `.eml` draft, and Open in email app.
- **Copy address** and **Copy subject** in a real browser. (**Copy message** worked on the VM. The
  script was otherwise only checked with a stand-in page in Node.)
- The Windows launcher's other cases: a file path with `&`, files on OneDrive, `py` missing but
  `python` present, the Microsoft Store Python shortcut, Python older than 3.8, running from inside
  a zip, and "Windows protected your PC". Only the structure of the `.bat` is checked by automated
  tests for these.
- A copy of the folder that arrived by download or email, which macOS may block.
