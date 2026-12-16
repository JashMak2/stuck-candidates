"""Classify each record and build the counts. Rules: DEFINITION.md."""
from . import dates
from .config import key

STUCK, ON_TRACK, CLOSED, MERGED, PROBLEM = "Stuck", "On track", "Closed", "Merged", "Problem"
CATEGORIES = (STUCK, ON_TRACK, CLOSED, MERGED, PROBLEM)
UNASSIGNED = "Unassigned"

# status key -> (why stuck, next action)
ADVICE = {
    "new candidate": ("Not yet screened", "Review, then send assessment or reject"),
    "send assessment": ("Assessment not sent or not finished", "Confirm it was sent, then remind them"),
    "assessment completed": ("Finished assessment, no follow-up recorded", "Call the candidate"),
    "interview requested": ("Invited, no booking recorded", "Call or text to book"),
    "interview scheduled": ("No outcome recorded", "Record the result and decide"),
    "offer sent": ("No answer recorded", "Follow up on the offer"),
}


class Entry:
    def __init__(self, record, category, days=None, why="", action="", please_check=False, limit=None):
        self.record = record
        self.row = record.row
        self.category = category
        self.days = days
        self.why = why
        self.action = action
        self.please_check = please_check
        self.limit = limit


class ManagerList:
    def __init__(self, name):
        self.name = name
        self.stuck = []
        self.flagged = []       # flagged, but not already listed as stuck or please check
        self.please_check = []
        self.counts = dict.fromkeys(CATEGORIES, 0)

    @property
    def needs_attention(self):
        return bool(self.stuck or self.flagged or self.please_check)


class Result:
    def __init__(self):
        self.rows_read = 0
        self.counts = dict.fromkeys(CATEGORIES, 0)
        self.managers = []      # named managers in name order, then Unassigned
        self.flagged = []
        self.problems = []
        self.merged = []        # (merged row, row it was merged into)
        self.blank_lines = 0
        self.broken_lines = []
        self.notices = []       # about the file itself; not put in emails
        self.warnings = []


def classify(record, as_of, cfg):
    row = record.row
    if row.problem:
        return Entry(record, PROBLEM, why=row.problem, action="Fix this line in the export")
    status = key(row.status)
    if status in cfg.closed:
        return Entry(record, CLOSED)
    if status not in cfg.limits:
        why = "Unknown status '%s'" % row.status if row.status else "Status is blank"
        return Entry(record, PROBLEM, why=why, action="Check and correct the status", please_check=True)

    why, action = ADVICE.get(status, ("Over the time limit for this status", "Review and update"))
    limit = cfg.limits[status]
    if row.date is None:
        note = "date '%s' is unreadable" % row.date_text if row.date_text else "no status date"
        return Entry(record, STUCK, why="%s (%s)" % (why, note), action=action, limit=limit)
    days = (as_of - row.date).days
    if days < 0:
        if cfg.plausible_date(row.status, row.date, as_of):
            return Entry(record, ON_TRACK, days, limit=limit)
        return Entry(record, PROBLEM, days,
                     "Status date is %d days in the future" % -days, "Correct the date",
                     please_check=True, limit=limit)
    if days > limit:
        return Entry(record, STUCK, days, why, action, limit=limit)
    return Entry(record, ON_TRACK, days, limit=limit)


def _stuck_order(entry):
    # Unknown days first, then longest waiting.
    return (entry.days is not None, -(entry.days or 0), entry.row.name.casefold(), entry.row.line)


def evaluate(records, export, as_of, cfg):
    rows = export.rows
    result = Result()
    result.rows_read = len(rows)
    result.blank_lines = export.blank_lines
    result.broken_lines = export.broken_lines
    managers = {}

    def manager_for(name):
        group = key(name)
        if group not in managers:
            managers[group] = ManagerList(name or UNASSIGNED)
        return managers[group]

    for record in records:
        entry = classify(record, as_of, cfg)
        manager = manager_for(record.manager)
        manager.counts[entry.category] += 1
        result.counts[entry.category] += 1
        for row in record.merged:  # counted under the manager named on that row
            manager_for(row.manager).counts[MERGED] += 1
            result.counts[MERGED] += 1
            result.merged.append((row, record.row))

        if entry.category == STUCK:
            manager.stuck.append(entry)
        elif entry.please_check:
            manager.please_check.append(entry)
        elif record.flagged:
            manager.flagged.append(entry)
        if record.flagged:
            result.flagged.append(entry)
        if entry.category == PROBLEM:
            result.problems.append(entry)

    for manager in managers.values():
        manager.stuck.sort(key=_stuck_order)
    result.managers = [managers[k] for k in sorted(managers, key=lambda k: (k == "", k))]
    result.problems.sort(key=lambda e: e.row.line)
    result.merged.sort(key=lambda pair: pair[0].line)

    if sum(result.counts.values()) != result.rows_read:
        raise RuntimeError("Row counts do not add up: %s for %d rows" % (result.counts, result.rows_read))

    result.warnings = _warnings(rows, as_of, cfg)
    if key(export.date_header.replace("_", " ")) == "last updated":
        result.notices.append("Using the 'Last Updated' column instead of 'Status Date'. It may reset "
                              "on any edit, so days stuck can be too low.")
    return result


def _warnings(rows, as_of, cfg):
    if not rows:
        return ["The export has no candidate rows."]
    warnings = []
    newest = max((row.date for row in rows if row.date and row.date <= as_of), default=None)
    if newest and (as_of - newest).days > cfg.stale_days:
        warnings.append("This export may be old: its newest status date is %s, %d days before %s."
                        % (dates.show(newest), (as_of - newest).days, dates.show(as_of)))
    swapped = [row.date_text for row in rows if dates.only_other_order(row.date_text, cfg.slash_dates)]
    if swapped:
        used, other = ("month/day", "day/month") if cfg.slash_dates == "mdy" else ("day/month", "month/day")
        warnings.append("%d date(s) such as %s are impossible as %s. The file may use %s, "
                        "so days stuck could be wrong." % (len(swapped), swapped[0], used, other))
    return warnings
