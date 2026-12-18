# What I'd build next, and what's reusable

## What I'd build next

1. **Remove the export step.** Pull candidates straight from Discovered every Monday and send the drafts for the office manager to approve. The CSV only exists because nothing is connected today.
2. **Track status history, not just the current status.** With every status change logged, "stuck" can be measured properly, and the 3 and 7 day limits can be tuned on real data instead of guessed.
3. **One-click actions in the email.** "Book interview" or "Reject" buttons that update Discovered, so managers act without logging in.
4. **Fix data at the source.** All 10 Electrician candidates had no hiring manager, and 5 rows had no status date. Making those fields required, or setting a default manager per job, removes most of the warnings.
5. **Package it as a single app.** Build one `.exe` for Windows (and one app for Mac) so nobody has to install Python. It also helps on locked-down PCs: IT approves one signed file instead of Python and a `.bat`. It would remove the Python checks from the launcher and half of the setup section.
6. **Test on her real setup.** Windows 11 with new Outlook was dry-run in a VM; classic Outlook and the web version are untested. I'd sit with her for the first run.

## What's reusable for the other 200 customers

Almost everything. The customer-specific parts are the status names, day limits, placeholder emails and manager addresses, and those already live in one settings file (config.ini). That makes it a built-in "stuck candidates" feature with defaults each customer can adjust.

The messy-data layer (column matching, mixed dates, duplicate handling, and accounting for every row) applies to any customer import, so it belongs in a shared library.

Across customers, the same data also gives a benchmark, for example: "your candidates wait 9 days after the assessment, similar companies wait 3." That's a strong reason for a customer to stay.

## How I worked

Two Claude Code agents in parallel: one building, one writing tests and doing independent reviews. Twice, all tests passed and the reviewer still found real bugs (silently merged candidates, shifted columns). That taught me not to trust a green test run alone.
