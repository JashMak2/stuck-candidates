"""Merge duplicate rows, detect conflicts and note other applications."""
import datetime

from .config import EMAIL, key


class Record:
    """One candidate application: the row kept, plus any rows merged into it."""

    def __init__(self, row, merged=(), flags=(), manager=None):
        self.row = row
        self.merged = list(merged)
        self.flags = list(flags)
        self.manager = row.manager if manager is None else manager
        self.other_jobs = []  # (job title, status) pairs
        self.shares = []      # up to 3 other names using this email
        self.shares_more = 0  # how many names beyond those

    @property
    def flagged(self):
        return bool(self.flags or self.shares)


def _has_email(row):
    return bool(EMAIL.match(row.email))


def merge(rows, as_of, cfg):
    groups = {}
    for row in rows:
        if not row.problem and _has_email(row) and row.job:
            group = (key(row.email), key(row.job), key(row.name))
        else:
            group = ("", row.line)  # never merged
        groups.setdefault(group, []).append(row)

    records = [_pick(group, as_of, cfg) for group in groups.values()]
    _note_other_jobs(records)
    _note_shared_emails(records)
    return records


def _pick(group, as_of, cfg):
    if len(group) == 1:
        return Record(group[0])

    def when(row):
        # An impossible future date says nothing about which row is newest.
        return row.date if cfg.plausible_date(row.status, row.date, as_of) else None

    def newest(row):
        # Latest date wins; on a tie, prefer the row that names a hiring manager.
        return (when(row) or datetime.date.min, bool(row.manager))

    dated = [when(row) for row in group if when(row)]
    latest = max(dated) if dated else None
    # Rows that could be the newest: those on the latest date, or with no usable date.
    candidates = [row for row in group if when(row) is None or when(row) == latest]
    determined = len({key(row.status) for row in candidates}) == 1
    differ = len({key(row.status) for row in group}) > 1

    flags = []
    if determined:
        kept = max(candidates, key=newest)
        if differ:
            stages = [cfg.stage(row.status) for row in group]
            if None in stages:
                flags.append("The entries disagree and include a blank or unknown status")
            elif cfg.stage(kept.status) < max(stages):
                flags.append("The newest entry is an earlier stage than an older one")
    else:
        unknown = [row for row in candidates if not cfg.is_known(row.status)]
        if not unknown:
            unknown = [row for row in group if not cfg.is_known(row.status)]
        if unknown:
            kept = max(unknown, key=newest)
        else:
            kept = max(group, key=lambda row: (cfg.stage(row.status),) + newest(row))
        flags.append("The entries disagree and it is not clear which is newest")

    if len({key(row.manager) for row in group if row.manager}) > 1:
        flags.append("The entries list different hiring managers")

    manager = kept.manager
    if not manager:
        named = [row for row in group if row.manager]
        manager = max(named, key=newest).manager if named else ""

    return Record(kept, [row for row in group if row is not kept], flags, manager)


def _note_other_jobs(records):
    by_person = {}
    for record in records:
        if _has_email(record.row) and record.row.job:
            person = (key(record.row.email), key(record.row.name))
            by_person.setdefault(person, []).append(record)
    for applications in by_person.values():
        if len(applications) < 2:
            continue
        for record in applications:
            record.other_jobs = [(other.row.job, other.row.status or "no status")
                                 for other in applications if other is not record]


def _note_shared_emails(records):
    by_email = {}
    for record in records:
        if _has_email(record.row):
            by_email.setdefault(key(record.row.email), []).append(record)
    for sharing in by_email.values():
        names = {}
        for record in sharing:
            names.setdefault(key(record.row.name), record.row.name or "a row with no name")
        if len(names) < 2:
            continue
        first = list(names)[:4]
        for record in sharing:
            own = key(record.row.name)
            record.shares = [names[n] for n in first if n != own][:3]
            record.shares_more = len(names) - 1 - len(record.shares)
