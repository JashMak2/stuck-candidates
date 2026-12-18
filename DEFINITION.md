# Stuck candidates: definition

## Stuck
A candidate is **stuck** when their status is open and days in that status are **more than** the limit.
Days = as-of date minus status date, in calendar days.

| Status (in stage order) | Limit (days) | Why stuck | Next action |
|---|---|---|---|
| New candidate | 7 | Not yet screened | Review, then send assessment or reject |
| Send Assessment | 7 | Assessment not sent or not finished | Confirm it was sent, then remind them |
| Assessment Completed | 3 | Finished assessment, no follow-up recorded | Call the candidate |
| Interview Requested | 3 | Invited, no booking recorded | Call or text to book |
| Interview Scheduled | 7 | No outcome recorded | Record the result and decide |
| Offer Sent | 7 | No answer recorded | Follow up on the offer |
| Rejected, Hired, Withdrawn | closed | | |

With a 3-day limit, a Friday finish is first stuck on Tuesday.

All limits and the list of closed statuses are in one config file.

## As-of date
- `--as-of YYYY-MM-DD`, default today.
- If the newest status date in the file is more than 14 days before the as-of date, print a warning (also shown in the report). The as-of date is never taken from the file.

## Dates
- The column is `Status Date`, or `Last Updated` with a warning that it may reset on any edit.
- Accepted: `2026-11-10`, `2026/11/10`, `12 Nov 2026`, `12-Nov-2026`, `Nov 12 2026`, `11/12/2026`, `11/12/26`, `11-12-2026`. Any time of day is dropped.
- Numeric dates that start with month or day are read as month/day (configurable). If any is impossible that way (like `25/11`), warn that the file may use day/month.
- Open status with a blank or unreadable date: **stuck, days unknown**, listed in the manager's email.
- Future date: on track for Interview Scheduled up to 60 days ahead (configurable). Further ahead, or any other open status, is a problem and goes in the manager's "Please check".

## Duplicates and conflicts
- Match on email + job title + name, ignoring case and extra spaces. **Different names are different people and are never merged**, including a blank name against a filled one. Only a real-looking email (`name@domain.tld`) can match; blank, `n/a` and the like never merge. Rows with no job title are never merged.
- Keep the newest row. The others count as merged and are listed in the report. An impossible future date does not count as newest.
- **Hiring manager:** between rows that are equally new, keep the one that names a manager. If the kept row has none, use the manager from the newest row that does. Status and date still come from the kept row.
- Flag clearly, and show all the rows, when:
  - the newest row is an earlier stage than an older one (including a reopened closed status);
  - rows differ in status and the newest can't be determined (blank date or same date). The furthest stage is kept, with closed statuses counting as furthest;
  - the rows name different hiring managers.
- A blank or unknown status has no stage. Any status conflict involving one is flagged. If the newest row can't be determined, the blank or unknown row is kept so the manager checks it.
- Placeholder emails (`noemail@noemail.com`, `none@none.com`, `n/a`, `na`, `none`; the list is in the config file) are treated as blank: never merged, never flagged as shared.
- Candidates whose email is also used under another name are each listed with their own status and flagged "shares an email with X".
- A flagged candidate is shown to the manager even if not over the limit.
- Each entry notes any other jobs the same name and email applied for.

## Reading the file
- The header must start in the first 5 lines, so a title line above it is fine.
- A file with no header is an error. A header with no rows means no candidates.
- Blank lines, including lines that are only commas, are skipped and counted separately.
- A row is malformed if a required column is missing, or if it has extra cells and the email does not look like an email or the date does not parse (empty spare cells with a blank email or date are accepted). It is also malformed if an email or a status is sitting in the wrong column. A missing optional cell is fine. No manager is taken from a malformed row.
- A properly quoted and closed field may contain line breaks, such as a notes column. A row whose quote never closes is flagged. If a multi-line row has an unclosed quote or the wrong cell count, each of its lines is read on its own and listed in the report.

## Row accounting
Every non-blank line after the header is counted exactly once, and the five counts add up to the rows read.

| Count | Meaning |
|---|---|
| Stuck | Open and over the limit, or date blank/unreadable |
| On track | Open and within the limit |
| Closed | Rejected, Hired or Withdrawn |
| Merged | Superseded by another row for the same email + job |
| Problem | Blank or unknown status, impossible future date, or malformed row. Listed with line number. All but malformed rows also go to the manager under "Please check" |

## Output
- One HTML report for the office manager: summary, warnings, each manager's list, unassigned, flags, problems.
- For each hiring manager who has stuck, flagged or "Please check" candidates, the report has a box with two options. **A: the ready draft**, a `.eml` file, one per manager, that opens as an editable draft (it worked in new Outlook on Windows 11). **B: any mail app**: **Open in email app** (a `mailto:` link with To and subject only, because mail apps drop or cut a body) and **Copy message** (the body only). Backup buttons **Copy address** and **Copy subject**. Nothing that gets copied contains "To:" or "Subject:" lines, because pasting them into the To box makes bad addresses. The tool sends nothing.
- **Please check** (in the manager's email and the report): rows with a blank or unknown status or an impossible future date, showing the status as written.
- Emails show each candidate's email, status date and limit, and never line numbers. Line numbers appear in the report only.
- Candidates with no hiring manager, including "Please check" ones, go in the report's Unassigned list.
- Python standard library only.

## Assumptions
Until the customer answers questions 12 and 16, the tool is built for this:
- **Windows 11 with Microsoft 365.** The office manager's Outlook version is unknown: it could be
  new Outlook, classic Outlook or Outlook on the web. The tool must not depend on any one of them.
  That is why there are two ways to send. The `.eml` draft (option A) is the fastest and works in
  new Outlook, but may open read-only in other versions. Option B (open a new email, then copy the
  message in) works in any mail app, so each email has both.
- **Her PC is not locked down by IT.** She can run a `.bat` file, and Python can be installed on it.
  If this is wrong, see "If something goes wrong" in the README.

## Questions for the customer
1. What does Status Date mean: when the status was set, or for Interview Scheduled, the interview date?
2. Does Interview Requested mean you invited them, or they asked for an interview?
3. Does Send Assessment mean it still needs sending, or it's sent and you're waiting?
4. Is a call recorded anywhere? Can the export include last-contacted date or interview time?
5. Are the limits above right? Should weekends count?
6. Are there statuses beyond those listed above, such as On Hold? Which are finished?
7. Who handles Electrician candidates? All 10 sample rows have no hiring manager.
8. When one person has two statuses for the same job, is that a reapplication or a mistake?
9. Do you ever write dates as day/month?
10. Is each export a full list or only changes? How old can a record get before you drop it?
11. What are the hiring managers' email addresses? The export doesn't include them.
12. Which computer and which Outlook does the office manager use? Is Python already on it?
13. Should managers see assessment scores?
14. Does applicant data have to stay on that computer?
15. What do you type when a candidate has no email?
16. Does IT manage the office manager's PC? Can she run a `.bat` file, and can Python be installed
    on it? (Question 12 asks which Outlook she uses: new Outlook, classic Outlook or Outlook on the web.)
