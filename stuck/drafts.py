"""Write one unsent .eml draft per hiring manager."""
import re
from email.message import EmailMessage
from email.policy import SMTP

from . import dates, report
from .config import key

_RESERVED = re.compile(r"(con|prn|aux|nul|com\d|lpt\d)$", re.IGNORECASE)


def _filename(name, used):
    base = re.sub(r"[^\w \-]", "", name).strip()[:60] or "manager"
    if _RESERVED.match(base):
        base += "-manager"
    candidate, number = base, 1
    while candidate.casefold() in used:
        number += 1
        candidate = "%s-%d" % (base, number)
    used.add(candidate.casefold())
    return candidate + ".eml"


def _block(entry, detail):
    lines = ["- " + report.who(entry.row)]
    if entry.row.email:
        lines.append("    " + entry.row.email)
    lines += ["    " + text for text in detail + report.notes(entry)]
    return lines + [""]


_TITLES = {"mr", "mrs", "ms", "mx", "dr"}


def _first_name(name):
    if "," in name:  # "Torres, Mike"
        name = name.split(",", 1)[1].strip() or name
    words = name.split()
    while len(words) > 1 and words[0].rstrip(".").casefold() in _TITLES:
        words.pop(0)
    return words[0]


def _summary(manager):
    checks = len(manager.flagged)
    text = "%d stuck, %d record%s to check" % (len(manager.stuck), checks, "" if checks == 1 else "s")
    if manager.please_check:
        text += ", %d with a status or date to check" % len(manager.please_check)
    text += "."
    timed = [e for e in manager.stuck if e.days is not None]
    if timed:
        longest = max(timed, key=lambda e: e.days)
        text += " Longest wait: %s (%s)." % (
            report.days_text(longest), longest.row.name or longest.row.email or "no name")
    return text


def body(manager, as_of, warnings):
    lines = ["Hi %s," % _first_name(manager.name), "", _summary(manager), "",
             "Here are the candidates who need your attention as of %s." % dates.show(as_of), ""]
    for warning in warnings:
        lines += ["NOTE: " + warning, ""]
    if manager.stuck:
        lines += ["STUCK (%d)" % len(manager.stuck), ""]
        for entry in manager.stuck:
            lines += _block(entry, [
                "%s, status date %s: %s (limit %d)" % (
                    entry.row.status, report.date_text(entry.row), report.days_text(entry), entry.limit),
                "Why: " + entry.why,
                "Next: " + entry.action])
    if manager.flagged:
        lines += ["RECORDS TO CHECK (%d)" % len(manager.flagged), ""]
        for entry in manager.flagged:
            if report.listed_under(entry):
                lines += ["- %s: see %s" % (report.who(entry.row), report.listed_under(entry).upper()), ""]
                continue
            lines += _block(entry, [
                "Status used: %s, status date %s" % (entry.row.status, report.date_text(entry.row)),
                "Next: Confirm which entry is right and correct the records" if entry.record.flags
                else "Next: Confirm this candidate's email address"])
    if manager.please_check:
        lines += ["PLEASE CHECK (%d)" % len(manager.please_check), ""]
        for entry in manager.please_check:
            lines += _block(entry, [
                "Status as written: %s, status date %s" % (
                    entry.row.status or "(blank)", report.date_text(entry.row)),
                "Problem: " + entry.why,
                "Next: " + entry.action])
    lines.append("Thank you")
    return "\n".join(lines) + "\n"


def compose(manager, as_of, warnings, cfg):
    """The email for one manager as (to, subject, body), or None if there is nothing to send."""
    if not manager.needs_attention or not any(
            e.record.manager for e in manager.stuck + manager.flagged + manager.please_check):
        return None  # nothing to send, or the Unassigned list
    # People, not listings: a flagged record that is also stuck counts once.
    count = len(manager.stuck) + len(manager.please_check) + sum(
        1 for e in manager.flagged if not report.listed_under(e))
    subject = "Candidates needing action (%d), as of %s" % (count, dates.show(as_of))
    return cfg.emails.get(key(manager.name), ""), subject, body(manager, as_of, warnings)


def compose_all(result, as_of, cfg):
    """{manager name: (to, subject, body)} for every manager who gets an email."""
    out = {}
    for manager in result.managers:
        message = compose(manager, as_of, result.warnings, cfg)
        if message:
            out[manager.name] = message
    return out


def write(result, as_of, cfg, folder, messages=None):
    """Return (manager name, path, has address) for each draft written."""
    written, used = [], set()
    for name, (address, subject, text) in (messages or compose_all(result, as_of, cfg)).items():
        message = EmailMessage()
        if address:
            message["To"] = address
        message["Subject"] = subject
        message["X-Unsent"] = "1"  # opens as an editable draft where supported
        message.set_content(text, charset="utf-8")
        path = folder / _filename(name, used)
        path.write_bytes(message.as_bytes(policy=SMTP))
        written.append((name, path, bool(address)))
    return written
