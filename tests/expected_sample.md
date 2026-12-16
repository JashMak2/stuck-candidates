# Expected results: sample_export.csv, --as-of 2026-12-01

Worked out by hand from DEFINITION.md before any code was written.
No stale-export warning (newest status date is 2026-11-30, 1 day before).

## Counts
| Manager | Stuck | On track | Closed | Merged | Problem | Rows |
|---|---|---|---|---|---|---|
| Dana Wu | 14 | 5 | 1 | 0 | 0 | 20 |
| Mike Torres | 6 | 5 | 3 | 3 | 0 | 17 |
| Unassigned | 6 | 4 | 0 | 0 | 0 | 10 |
| **Total** | **26** | **14** | **4** | **3** | **0** | **47** |

Flagged: Tara Reyes (HVAC Technician), Rosa Lopez (Plumber). Both on track.
Drafts: 2 (Dana Wu, Mike Torres).

## Lines by category (file line numbers, header = line 1)
- Stuck, Dana Wu: 2, 9, 15, 20, 33, 34, 36, 37, 39, 41, 42, 43, 44, 46
- Stuck, Mike Torres: 3, 4, 5, 7, 13, 26
- Stuck, Unassigned: 10, 18, 21, 22, 32, 45
- On track: 8, 12, 14, 16, 17, 19, 23, 24, 27, 28, 30, 35, 40, 48
- Closed: 11, 29, 31, 38
- Merged: 6 (into 48), 25 (into 24), 47 (into 5)

## Hand-checked rows, one per status
| Line | Candidate | Status | Status date | Days | Limit | Expected |
|---|---|---|---|---|---|---|
| 24 | Tara Reyes | New candidate | 30 Nov 2026 | 1 | 7 | On track, flagged: older row (line 25) was Offer Sent |
| 46 | Quinn Santos | Send Assessment | blank | unknown | 7 | Stuck, Dana Wu |
| 14 | Carla Patel | Assessment Completed | 2026-11-28 | 3 | 3 | On track (not more than 3) |
| 13 | Kai Brown | Interview Requested | 11/11/2026 | 20 | 3 | Stuck, Mike Torres |
| 17 | Marco Garcia | Interview Scheduled | 2026-11-28 | 3 | 7 | On track |
| 37 | Carla Garcia | Offer Sent | 18 Nov 2026 | 13 | 7 | Stuck, Dana Wu |
| 11 | Jade Lee | Rejected | 27 Nov 2026 | 4 | none | Closed |
