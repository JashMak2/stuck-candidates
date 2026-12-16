"""Write one unsent .eml draft per hiring manager."""
import re
from email.message import EmailMessage
from email.policy import SMTP

from . import report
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


def body(manager, as_of, warnings):
    lines = ["Hi %s," % manager.name, "",
             "Here are the candidates who need your attention as of %s." % as_of.isoformat(), ""]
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


def write(result, as_of, cfg, folder):
    """Return (manager name, path, has address) for each draft written."""
    written, used = [], set()
    for manager in result.managers:
        group = key(manager.name)
        if not manager.needs_attention or not any(
                e.record.manager for e in manager.stuck + manager.flagged + manager.please_check):
            continue  # nothing to send, or the Unassigned list
        message = EmailMessage()
        address = cfg.emails.get(group)
        if address:
            message["To"] = address
        count = len(manager.stuck) + len(manager.flagged) + len(manager.please_check)
        message["Subject"] = "Candidates needing action (%d), as of %s" % (count, as_of.isoformat())
        message["X-Unsent"] = "1"  # opens as an editable draft where supported
        message.set_content(body(manager, as_of, result.warnings), charset="utf-8")
        path = folder / _filename(manager.name, used)
        path.write_bytes(message.as_bytes(policy=SMTP))
        written.append((manager.name, path, bool(address)))
    return written
