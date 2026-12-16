# Test inputs

Run every file with `--as-of 2026-12-01`. Expected results come from `DEFINITION.md`.
Items marked **Assumption** are not settled there; if the tool differs, decide which is right before calling it a bug.

Line numbers count the header as line 1. In every file the five counts must add up to the rows read.
Days at this as-of date: 30 Nov = 1, 28 Nov = 3, 27 Nov = 4, 23 Nov = 8, 20 Nov = 11.

## Summary

| File | Rows | Stuck | On track | Closed | Merged | Problem |
|---|---|---|---|---|---|---|
| header_only.csv | 0 | 0 | 0 | 0 | 0 | 0 |
| reordered_extra_columns.csv | 6 | 3 | 2 | 1 | 0 | 0 |
| semicolon.csv | 6 | 3 | 2 | 1 | 0 | 0 |
| blank_managers.csv | 5 | 2 | 1 | 1 | 0 | 1 |
| blank_dates.csv | 7 | 6 | 0 | 1 | 0 | 0 |
| unreadable_dates.csv | 7 | 6 | 0 | 1 | 0 | 0 |
| day_first_date.csv | 3 | 2 | 1 | 0 | 0 | 0 |
| statuses.csv | 10 | 0 | 1 | 3 | 0 | 6 |
| exact_duplicates.csv | 13 | 5 | 2 | 2 | 4 | 0 |
| conflicting_statuses.csv | 18 | 1 | 4 | 2 | 9 | 2 |

## empty.csv
**Tests:** a zero-byte file.
**Expect:** this is a broken export. A clear error saying the file is empty or has no header, a non-zero exit, no traceback, and no report or `.eml`.

## header_only.csv
**Tests:** a valid header with no rows.
**Expect:** this is a quiet week. Exit 0, a "no candidates" message, every count 0 and no `.eml` drafts.

## reordered_extra_columns.csv
**Tests:** columns are found by name, not position. Extra columns `Source`, `Notes`, `Phone` are ignored, including a quoted comma and a note reading "Status: Hired".
**Expect:** stuck: Avery (11 days), Casey (4), Finley (8). On track: Blake (1), Devon (3, not over the limit). Closed: Emery. Drafts for Dana Wu and Mike Torres.

## semicolon.csv
**Tests:** `;` as the separator. Same candidates as `reordered_extra_columns.csv`.
**Expect:** semicolons are read the same as commas, so exit 0 and the same result as that file.

## blank_managers.csv
**Tests:** empty and spaces-only Hiring Manager.
**Expect:** Gale (stuck) and Jules (On Hold, "Please check") are in the report's Unassigned list. Harper is on track and Indy closed. The only draft is for Mike Torres (Kit). No draft addressed to a blank name.

## blank_dates.csv
**Tests:** blank Status Date (one is spaces only) for every open status and one closed.
**Expect:** the six open rows are **stuck, days unknown** and listed in their manager's email, including Interview Scheduled. Reese is closed. No stale-export warning crash, although the file has no dates at all.

## unreadable_dates.csv
**Tests:** text, 30 February, month 13, month and year only, a spreadsheet serial number, `TBD`, `n/a`.
**Expect:** the six open rows are **stuck, days unknown**. Yael is closed. No traceback, and no guessed date.

## day_first_date.csv
**Tests:** `25/11/2026` when slash dates are read month/day.
**Expect:** Zion (line 2) is **stuck, days unknown**. It must not be silently read as 25 November (which would be 6 days, on track). Arden's `11/12/2026` is 12 November: stuck, 19 days. Bell is on track (6 days).
If the tool is configured for day/month, these results change.

## statuses.csv
**Tests:** closed, unknown, blank and future-dated rows.
**Expect:**
- Closed: Cleo (Hired), Drew (Withdrawn), Ellis (Rejected, blank date).
- Problem, "Please check", status shown exactly as written: Flynn (`On Hold`), Gray (blank), Haven (spaces), Iris (`Intervew Scheduled`), Joss (blank, no manager, so Unassigned).
- Problem, "Please check": Lee (Offer Sent with a future date), line 11, so it is in the manager's email.
- On track: Kerry (Interview Scheduled, future date).
- Problem lines: 5, 6, 7, 8, 9, 11.

`On Hold` counts as unknown because it is not in the status table (customer question 6).

## exact_duplicates.csv
**Tests:** duplicate matching and its limits.
**Expect:** no conflict flags anywhere.
- Max, three identical rows: 1 stuck, 2 merged.
- Nico, differing only in case and surrounding spaces: 1 on track, 1 merged.
- Ola, identical with blank dates: 1 stuck (days unknown), 1 merged.
- Page, two different jobs: not merged (1 stuck, 1 on track), each entry notes the other job.
- Quill (no email): never merged, 2 stuck.
- Rory (no job title): never merged, 2 closed.

## conflicting_statuses.csv
**Tests:** same email and job with different statuses. Nine people, two rows each, so 9 merged. Flagged entries show both rows.

| Person | Rows | Kept | Count | Flag |
|---|---|---|---|---|
| Ash | Offer Sent 24 Nov, New 30 Nov | New | On track | Yes, went backward |
| Bay | Rejected 10 Nov, New 29 Nov | New | On track | Yes, reopened |
| Cam | New 10 Nov, Interview Requested 30 Nov | Interview Requested | On track | No |
| Dale | Scheduled and Completed, both 25 Nov | Interview Scheduled | On track | Yes, same date |
| Eden | Send Assessment (no date), Offer Sent 20 Nov | Offer Sent | Stuck (11) | Yes, newest unknown |
| Fran | Offer Sent and Hired, both 20 Nov | Hired | Closed | Yes, same date |
| Gia | Interview Requested and On Hold, both 20 Nov | On Hold | Problem | Yes, Please check |
| Hollis | Send Assessment 10 Nov, On Hold 28 Nov | On Hold | Problem | Yes, Please check |
| Ira | Offer Sent 10 Nov, Hired 25 Nov | Hired | Closed | No |

Flagged people appear in their manager's email even when on track or closed (Ash, Bay, Dale, Fran).

## Large file (`tests/make_large.py`)
```
python3 tests/make_large.py            # writes tests/data/large.csv and large.expected.json
python3 tests/make_large.py --as-of 2026-12-01 --seed 1 --rows 12000 --out /some/path.csv
```
**Tests:** volume and mixed mess: all date formats, blank, unreadable and day-first dates, blank managers, unknown and blank statuses, future dates, duplicates, conflicts, stray case and spaces, quoted commas, non-ASCII names, an extra column.
**Expect:** run the tool with the same `--as-of`. Its row total and five counts must equal those in `large.expected.json`, and the number of flagged candidates must equal `flagged`. The same seed gives the same file. It must finish without errors in under 30 seconds.
