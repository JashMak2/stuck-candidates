#!/usr/bin/env python3
"""Generate a large, messy applicant export plus the counts a correct run should report.

Expected counts are known by construction: each scenario below states its own outcome,
and every scenario uses its own email, so scenarios never affect each other.
Limits and rules are from DEFINITION.md.
"""
import argparse
import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path

LIMITS = {"New candidate": 7, "Send Assessment": 7, "Assessment Completed": 3,
          "Interview Requested": 3, "Interview Scheduled": 7, "Offer Sent": 7}
OPEN = list(LIMITS)  # stage order
CLOSED = ["Rejected", "Hired", "Withdrawn"]
JOBS = ["Office Assistant", "HVAC Technician", "Plumber", "Electrician",
        "Customer Service Rep"]
MANAGERS = ["Dana Wu", "Mike Torres", "Priya Shah", ""]
FIRST = ["Ana", "Ben", "Carla", "Dev", "Eli", "José", "Zoë", "Kai", "Lena", "Omar"]
LAST = ["Smith", "Lee", "Nguyen", "O'Brien", "Garcia", "Muñoz", "Kim", "Patel, Jr."]
HEADER = ["Candidate Name", "Email", "Job Title", "Hiring Manager", "Status",
          "Status Date", "Assessment Score", "Source"]

# scenario name -> relative weight
SCENARIOS = {
    "stuck": 24, "on_track": 20, "closed": 14, "blank_date": 5, "bad_date": 3,
    "day_first": 2, "unknown_status": 4, "blank_status": 2, "future_booked": 3,
    "future_problem": 2, "exact_dup": 6, "progressed": 6, "backward": 3,
    "reopened": 2, "same_day": 2, "hold_newer": 2,
}


def generate(rows, seed, as_of):
    rng = random.Random(seed)
    counts = dict.fromkeys(["stuck", "on_track", "closed", "merged", "problem"], 0)
    flagged = 0
    out = []

    def fmt(days_ago):
        d = as_of - timedelta(days=days_ago)
        return rng.choice([d.isoformat(), f"{d.day} {d:%b %Y}", f"{d:%m/%d/%Y}"])

    def over(status):
        return fmt(LIMITS[status] + rng.randint(1, 30))

    def within(status):
        return fmt(rng.randint(0, LIMITS[status]))

    n = 0
    while len(out) < rows:
        n += 1
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        email = f"person{n}@example.com"
        job, manager = rng.choice(JOBS), rng.choice(MANAGERS)
        score = rng.choice(["", str(rng.randint(30, 100))])

        def row(status, when):
            return [name, email, job, manager, status, when, score,
                    rng.choice(["Indeed", "Referral", "Walk-in", ""])]

        kind = rng.choices(list(SCENARIOS), weights=SCENARIOS.values())[0]
        status = rng.choice(OPEN)
        flag = False
        if kind == "stuck":
            group, result = [row(status, over(status))], "stuck"
        elif kind == "on_track":
            group, result = [row(status, within(status))], "on_track"
        elif kind == "closed":
            when = rng.choice([fmt(rng.randint(0, 90)), "", "TBD"])
            group, result = [row(rng.choice(CLOSED), when)], "closed"
        elif kind == "blank_date":
            group, result = [row(status, rng.choice(["", "   "]))], "stuck"
        elif kind == "bad_date":
            when = rng.choice(["TBD", "yesterday", "2026-02-30", "13/45/2026"])
            group, result = [row(status, when)], "stuck"
        elif kind == "day_first":
            d = as_of - timedelta(days=rng.randint(0, 60))
            while d.day <= 12:  # must be impossible as month/day
                d -= timedelta(days=1)
            group, result = [row(status, f"{d:%d/%m/%Y}")], "stuck"
        elif kind in ("unknown_status", "blank_status"):
            bad = (rng.choice(["On Hold", "Intervew Scheduled", "Pending"])
                   if kind == "unknown_status" else rng.choice(["", "  "]))
            group, result = [row(bad, fmt(rng.randint(0, 30)))], "problem"
        elif kind == "future_booked":
            group = [row("Interview Scheduled", fmt(-rng.randint(1, 20)))]
            result = "on_track"
        elif kind == "future_problem":
            status = rng.choice([s for s in OPEN if s != "Interview Scheduled"])
            group, result = [row(status, fmt(-rng.randint(1, 20)))], "problem"
        elif kind == "exact_dup":
            first = row(status, over(status))
            group = [first] + [list(first) for _ in range(rng.randint(1, 2))]
            # same key, different case and padding
            group[-1][1] = f"  {email.upper()} "
            group[-1][2] = f" {job.lower()}  "
            result = "stuck"
        elif kind == "progressed":
            i = rng.randrange(1, len(OPEN))
            group = [row(rng.choice(OPEN[:i]), fmt(rng.randint(40, 60))),
                     row(OPEN[i], within(OPEN[i]))]
            result = "on_track"
        elif kind == "backward":
            i = rng.randrange(1, len(OPEN))
            j = rng.randrange(i)
            group = [row(OPEN[i], fmt(rng.randint(40, 60))),
                     row(OPEN[j], within(OPEN[j]))]
            result, flag = "on_track", True
        elif kind == "reopened":
            group = [row(rng.choice(CLOSED), fmt(rng.randint(40, 60))),
                     row(status, within(status))]
            result, flag = "on_track", True
        elif kind == "same_day":
            i = rng.randrange(1, len(OPEN))
            when = over(OPEN[i])
            group = [row(rng.choice(OPEN[:i]), when), row(OPEN[i], when)]
            result, flag = "stuck", True
        else:  # hold_newer
            group = [row(status, fmt(rng.randint(40, 60))),
                     row("On Hold", fmt(rng.randint(0, 30)))]
            result, flag = "problem", True

        if len(out) + len(group) > rows:
            continue  # too big for the space left; draw again
        out.extend(group)
        counts[result] += 1
        counts["merged"] += len(group) - 1
        flagged += flag

    rng.shuffle(out)
    return out, {"as_of": as_of.isoformat(), "seed": seed, "rows": len(out),
                 **counts, "flagged": flagged}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rows", type=int, default=12000)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--as-of", type=date.fromisoformat, default=date(2026, 12, 1))
    p.add_argument("--out", type=Path,
                   default=Path(__file__).parent / "data" / "large.csv")
    a = p.parse_args()
    rows, expected = generate(a.rows, a.seed, a.as_of)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        w.writerows(rows)
    a.out.with_suffix(".expected.json").write_text(json.dumps(expected, indent=2) + "\n")
    print(json.dumps(expected))


if __name__ == "__main__":
    main()
