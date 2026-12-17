"""Write the HTML report, and the entry wording shared with the email drafts."""
from html import escape
from urllib.parse import quote

from . import dates, rules
from .config import EMAIL, key


def who(row):
    name = row.name or row.email or "(no name)"
    return "%s, %s" % (name, row.job or "no job title")


def days_text(entry):
    return "days unknown" if entry.days is None else "%d day%s" % (entry.days, "" if entry.days == 1 else "s")


def date_text(row):
    """The status date in one unambiguous form."""
    if row.date:
        return dates.show(row.date)
    return "'%s' (unreadable)" % row.date_text if row.date_text else "missing"


def _entry_text(row, record, line_numbers):
    parts = ["%s (%s)" % (row.status or "blank status", date_text(row))]
    rows = [record.row] + record.merged
    if len({key(r.manager) for r in rows if r.manager}) > 1:
        parts.append("manager %s" % (row.manager or "blank"))
    text = ", ".join(parts)
    return "line %d: %s" % (row.line, text) if line_numbers else text


def notes(entry, line_numbers=False):
    """Extra lines shown under an entry: conflicts and other applications."""
    record = entry.record
    out = []
    if record.flags:
        all_rows = sorted([record.row] + record.merged, key=lambda r: r.line)
        text = "CHECK: the export has %d entries for this person and job. %s. Entries: %s." % (
            len(all_rows), ". ".join(record.flags),
            "; ".join(_entry_text(r, record, line_numbers) for r in all_rows))
        if line_numbers:
            text += " Kept line %d." % record.row.line
        else:
            text += " Status used: %s." % (record.row.status or "blank")
        out.append(text)
    if record.shares:
        more = " and %d others" % record.shares_more if record.shares_more else ""
        out.append("CHECK: shares an email with %s%s." % (", ".join(record.shares), more))
    if record.other_jobs:
        out.append("Also applied for: " +
                   ", ".join("%s (%s)" % pair for pair in record.other_jobs))
    return out


def _table(headings, rows):
    head = "".join("<th>%s</th>" % escape(h) for h in headings)
    body = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % cell for cell in row) for row in rows)
    return "<table><tr>%s</tr>%s</table>" % (head, body)


def _candidate(entry):
    if entry.row.problem:
        return escape(entry.row.raw)
    extra = "".join('<div class="%s">%s</div>' % ("flag" if n.startswith("CHECK") else "note", escape(n))
                    for n in notes(entry, line_numbers=True))
    email = entry.row.email
    if not EMAIL.match(email):
        email = "No usable email, so not checked for duplicates"
    return '<b>%s</b><div class="note">%s</div>%s' % (escape(who(entry.row)), escape(email), extra)


def listed_under(entry):
    """The other section that already shows this entry in full, if any."""
    if entry.category == rules.STUCK:
        return "Stuck"
    return "Please check" if entry.please_check else None


def _manager_section(manager, message=None):
    parts = ["<h2>%s</h2>" % escape(manager.name)]
    if message:
        parts.append(_email_box(message))
    if not manager.needs_attention:
        parts.append("<p>%s</p>" % ("See Problem rows below." if manager.counts[rules.PROBLEM]
                                    else "Nothing to action."))
    if manager.stuck:
        parts.append("<h3>Stuck (%d)</h3>" % len(manager.stuck))
        parts.append(_table(
            ("Candidate", "Status", "Status date", "Why stuck", "Days", "Limit", "Next action"),
            [(_candidate(e), escape(e.row.status), escape(date_text(e.row)), escape(e.why),
              "unknown" if e.days is None else str(e.days), str(e.limit), escape(e.action))
             for e in manager.stuck]))
    if manager.flagged:
        parts.append("<h3>Records to check (%d)</h3>" % len(manager.flagged))
        parts.append(_table(("Candidate", "Status kept"),
                            [("<b>%s</b>: see %s" % (escape(who(e.row)), listed_under(e)) if listed_under(e)
                              else _candidate(e), escape(e.row.status)) for e in manager.flagged]))
    if manager.please_check:
        parts.append("<h3>Please check (%d)</h3>" % len(manager.please_check))
        parts.append(_table(("Candidate", "Status as written", "Status date", "Problem", "Next action"),
                            [(_candidate(e), escape(e.row.status or "(blank)"), escape(date_text(e.row)),
                              escape(e.why), escape(e.action)) for e in manager.please_check]))
    return "".join(parts)


MAILTO_LIMIT = 1800  # longest mailto: link we make; some mail apps cut off longer ones


def mailto(to, subject, text):
    """A mailto: link with To and subject, and the body only if the whole link is short enough.
    Returns (link, body included)."""
    head = "mailto:%s?subject=%s" % (quote(to, safe="@,"), quote(subject, safe=""))
    full = head + "&body=" + quote(text.replace("\n", "\r\n"), safe="")
    return (full, True) if len(full) < MAILTO_LIMIT else (head, False)


def _email_box(message):
    """Buttons that work in any mail program, so nothing depends on .eml files opening."""
    to, subject, text = message
    link, with_body = mailto(to, subject, text)
    shown = "To: %s\nSubject: %s\n\n%s" % (to, subject, text)
    address = ("To: " + escape(to)) if to else ("No address for this manager in config.ini. "
                                                  "Type it in To when you send.")
    note = "" if with_body else (
        '<p class="warning">This email is too long for \"Open in email app\" to fill in the text. '
        "Use <b>Copy email</b>, then paste it into a new email.</p>")
    return ('<div class="mail"><p class="note">%s</p>'
            '<button type="button" class="copy">Copy email</button> '
            '<a class="button" href="%s">Open in email app</a> <span class="status" role="status"></span>'
            "%s<details><summary>Show the email text</summary><pre>%s</pre></details></div>"
            % (address, escape(link, quote=True), note, escape(shown)))


SCRIPT = """document.addEventListener('click', function (event) {
  var button = event.target.closest('button.copy');
  if (!button) return;
  var box = button.closest('.mail'), pre = box.querySelector('pre'), status = box.querySelector('.status');
  function copied() { status.textContent = 'Copied. Paste it into a new email.'; }
  function failed() {
    box.querySelector('details').open = true;
    var range = document.createRange(); range.selectNodeContents(pre);
    var selection = window.getSelection(); selection.removeAllRanges(); selection.addRange(range);
    status.textContent = 'It could not copy by itself. The text is selected below: press Ctrl+C, then paste it into a new email.';
  }
  function oldWay() {
    try {
      var area = document.createElement('textarea');
      area.value = pre.textContent; area.style.position = 'fixed'; area.style.opacity = '0';
      document.body.appendChild(area); area.select();
      var done = document.execCommand('copy');
      document.body.removeChild(area);
      if (done) copied(); else failed();
    } catch (error) { failed(); }
  }
  if (navigator.clipboard && window.isSecureContext) {
    navigator.clipboard.writeText(pre.textContent).then(copied, oldWay);
  } else { oldWay(); }
});"""


STYLE = """body{font-family:Arial,sans-serif;margin:2em;color:#222}
table{border-collapse:collapse;margin-bottom:1.5em;width:100%}
th,td{border:1px solid #ccc;padding:6px 8px;text-align:left;vertical-align:top}
th{background:#f0f0f0}.note{color:#555;font-size:90%}
.flag,.warning{background:#fff3cd;padding:4px 6px;font-weight:bold}
.mail{border:1px solid #ccc;background:#fafafa;padding:8px 10px;margin:0 0 1em}
button.copy,a.button{font:inherit;padding:6px 12px;border:1px solid #555;border-radius:4px;background:#fff;
color:#222;text-decoration:none;cursor:pointer;display:inline-block}
.status{margin-left:8px;font-weight:bold}pre{white-space:pre-wrap;background:#fff;padding:8px;border:1px solid #ddd}
@media print{.mail button,.mail a.button{display:none}}"""


HOW_TO_USE = ("<h2>How to use this report</h2><p>Under each manager's name, click <b>Copy email</b> "
              "and paste it into a new email, or click <b>Open in email app</b>. Check it and send it. "
              "The .eml drafts in this folder are an extra way to do the same. "
              "Nothing is sent automatically. Handle the <b>Unassigned</b> "
              "list and <b>Records to check</b> yourself, and fix any <b>Problem rows</b> in your "
              "applicant system. Records to check also appear in the manager's draft, so agree "
              "who is following them up.</p>")


def render(result, as_of, source_name, messages=None):
    """messages: {manager name: (to, subject, body)}, from drafts.compose_all."""
    messages = messages or {}
    parts = ['<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
             "<title>Stuck candidates %s</title><style>%s</style></head><body>" % (dates.show(as_of), STYLE),
             "<h1>Stuck candidates as of %s</h1><p>From %s</p>" % (dates.show(as_of), escape(source_name)), HOW_TO_USE]
    parts += ['<p class="warning">%s</p>' % escape(w) for w in result.notices + result.warnings]
    if result.broken_lines:
        parts.append('<p class="warning">Unclosed quote or broken row on line(s) %s. '
                     "Check these lines in the export.</p>"
                     % ", ".join(map(str, result.broken_lines)))

    parts.append("<h2>Summary</h2>")
    names = ("Manager",) + rules.CATEGORIES + ("Rows", "Records to check")

    def line(label, counts):
        return (label,) + tuple(str(counts[c]) for c in rules.CATEGORIES) + (str(sum(counts.values())),)

    summary = [line(escape(m.name), m.counts) + (str(len(m.flagged)),) for m in result.managers]
    summary.append(line("<b>Total</b>", result.counts) + (str(len(result.flagged)),))
    parts.append(_table(names, summary))
    parts.append("<p>Rows read: %d. Blank lines skipped: %d.</p>" % (result.rows_read, result.blank_lines))

    parts += [_manager_section(m, messages.get(m.name)) for m in result.managers]

    parts.append("<h2>Flagged: records to check (%d)</h2>" % len(result.flagged))
    if result.flagged:
        parts.append(_table(("Candidate", "Manager"),
                            [(_candidate(e), escape(e.record.manager or rules.UNASSIGNED))
                             for e in result.flagged]))
    parts.append("<h2>Problem rows (%d)</h2>" % len(result.problems))
    if result.problems:
        parts.append(_table(("Line", "Candidate", "Manager", "Problem"),
                            [(str(e.row.line), escape(e.row.raw if e.row.problem else who(e.row)),
                              escape(e.record.manager or rules.UNASSIGNED), escape(e.why))
                             for e in result.problems]))
    parts.append("<h2>Merged rows (%d)</h2>" % len(result.merged))
    if result.merged:
        parts.append(_table(
            ("Line", "Candidate", "Status", "Status date", "Manager", "Merged into line"),
            [(str(row.line), escape(who(row)), escape(row.status or "(blank)"), escape(date_text(row)),
              escape(row.manager or "(blank)"), str(into.line)) for row, into in result.merged]))
    parts.append("<script>%s</script></body></html>\n" % SCRIPT)
    return "\n".join(parts)
