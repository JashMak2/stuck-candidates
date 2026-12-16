"""Read the export CSV, matching columns by header name."""
import codecs
import csv
import io
import os
import re

from . import dates
from .config import EMAIL, key

_EMAIL_IN_TEXT = re.compile(r"[^@\s,;\"]+@[^@\s,;\"]+\.\w+")

# field -> (name shown in errors, accepted headers, preferred first)
COLUMNS = {
    "name": ("Candidate Name", ("candidate name", "name", "candidate")),
    "email": ("Email", ("email",)),
    "job": ("Job Title", ("job title",)),
    "manager": ("Hiring Manager", ("hiring manager", "manager")),
    "status": ("Status", ("status", "stage")),
    "date": ("Status Date", ("status date", "last updated")),
}
HEADER_LINES = 5  # the header must start within this many lines


class ReadError(Exception):
    pass


class Row:
    def __init__(self, line, name="", email="", job="", manager="", status="",
                 date_text="", date=None, problem=None, raw=""):
        self.line = line
        self.name = name
        self.email = email
        self.job = job
        self.manager = manager
        self.status = status
        self.date_text = date_text
        self.date = date
        self.problem = problem  # set when the line could not be read as a candidate
        self.raw = raw


class Export:
    def __init__(self):
        self.rows = []
        self.blank_lines = 0
        self.date_header = ""  # the column used as Status Date, as titled
        self.broken_lines = []  # lines with an unclosed quote, or part of a broken row


def _decode(data):
    if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return data.decode("utf-16", errors="replace")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def _clean(text):
    """Trim, and turn line breaks, tabs and repeated spaces into single spaces."""
    return " ".join(text.split())


def _parse_line(line, delimiter):
    return next(csv.reader([line.rstrip("\r\n")], delimiter=delimiter), [])


def _match_header(cells):
    """Return ({field: column index}, [repeated column names])."""
    titles = [_clean(cell.replace("_", " ")).casefold() for cell in cells]
    found, repeated = {}, []
    for field, (shown, aliases) in COLUMNS.items():
        for alias in aliases:
            hits = [i for i, title in enumerate(titles) if title == alias]
            if hits:
                found[field] = hits[0]
                if len(hits) > 1:
                    repeated.append(shown)
                break
    return found, repeated


def _find_header(lines):
    """Look for the header near the top. Returns (delimiter, columns, cells, lines used)."""
    best = {}
    for delimiter in ",;\t":
        reader = csv.reader(lines, delimiter=delimiter)
        start = 0
        try:
            for cells in reader:
                if start >= HEADER_LINES:
                    break
                start = reader.line_num
                found, repeated = _match_header(cells)
                if len(found) == len(COLUMNS):
                    if repeated:
                        raise ReadError("The column '%s' appears twice" % repeated[0])
                    return delimiter, found, cells, reader.line_num
                if len(found) > len(best):
                    best = found
        except csv.Error:
            continue
    missing = [shown for field, (shown, _) in COLUMNS.items() if field not in best]
    raise ReadError("Missing column(s): %s. The header row must be in the first %d lines."
                    % (", ".join(missing), HEADER_LINES))


def _quotes_close(lines, delimiter):
    """False if a quoted field is never closed, or text follows its closing quote."""
    try:
        list(csv.reader(lines, delimiter=delimiter, strict=True))
    except csv.Error:
        return False
    return True


def _named(header):
    """Number of header columns, ignoring untitled ones at the end."""
    count = len(header)
    while count and not header[count - 1].strip():
        count -= 1
    return count


def _shape_problem(cells, header, columns, statuses, slash_dates, placeholders):
    """Why this line cannot be trusted as a candidate, or None."""
    if len(cells) <= max(columns.values()):
        return "Malformed row: too few cells, a required column is missing"

    def cell(field):
        return _clean(cells[columns[field]])

    email, date = cell("email"), cell("date")
    if key(email) in placeholders:
        email = ""
    good_email = bool(EMAIL.match(email))
    shifted = "Malformed row: the columns look shifted, possibly an unquoted comma"
    # Signs of a shift whatever the cell count: an email or a status in the wrong column.
    if email and not good_email and EMAIL.match(cell("job")):
        return shifted
    if key(date) in statuses:
        return shifted
    extra = cells[_named(header):]
    if extra:
        spare = not any(c.strip() for c in extra)  # only empty cells left over
        bad_email = not good_email and (email or not spare)
        bad_date = not dates.parse(date, slash_dates) and (date or not spare)
        if bad_email or bad_date:
            return "Malformed row: too many cells, possibly an unquoted comma"
    return None


def _add(export, line, cells, raw, columns, header, statuses, slash_dates, placeholders):
    if not any(cell.strip() for cell in cells):
        export.blank_lines += 1
        return
    problem = _shape_problem(cells, header, columns, statuses, slash_dates, placeholders)
    if problem:
        export.rows.append(Row(line, problem=problem, raw=_clean(raw)))
        return
    values = {field: _clean(cells[i]) for field, i in columns.items()}
    if key(values["email"]) in placeholders:
        values["email"] = ""
    export.rows.append(Row(line, date=dates.parse(values["date"], slash_dates), raw=_clean(raw),
                           date_text=values.pop("date"), **values))


def read(path, slash_dates="mdy", statuses=(), placeholders=()):
    """Read the export. Every non-blank line after the header ends up in a Row."""
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except OSError as error:
        raise ReadError("Cannot open %s: %s" % (os.path.basename(path), error.strerror))
    if data.startswith(b"PK"):
        raise ReadError("%s is an Excel (.xlsx) file, not a CSV. In Excel choose "
                        "File > Save As, pick CSV, and run this on the saved file." % os.path.basename(path))

    text = _decode(data).replace("\x00", "")
    lines = list(io.StringIO(text, newline=""))
    if not any(line.strip(' ,;\t\r\n"') for line in lines):
        raise ReadError("%s is empty: there is no header row." % os.path.basename(path))

    csv.field_size_limit(10 * 1024 * 1024)
    delimiter, columns, header, used = _find_header(lines)
    export = Export()
    export.date_header = _clean(header[columns["date"]])
    body = lines[used:]
    reader = csv.reader(body, delimiter=delimiter)
    done = 0
    try:
        for cells in reader:
            start, done = done, reader.line_num
            chunk = body[start:done]
            closed = _quotes_close(chunk, delimiter)
            first = used + start + 1
            # A properly closed field may contain line breaks, such as a notes column.
            # A short record with an email on a later line has probably swallowed a row.
            whole = done - start == 1 or (
                closed
                and not _shape_problem(cells, header, columns, statuses, slash_dates, placeholders)
                and (len(cells) >= _named(header)
                     or not any(_EMAIL_IN_TEXT.search(line) for line in chunk[1:])))
            if whole:
                if not closed:
                    export.broken_lines.append(first)
                _add(export, first, cells, "".join(chunk), columns, header, statuses, slash_dates, placeholders)
                continue
            # Otherwise read each line on its own, so one bad quote cannot swallow
            # the candidates after it.
            for offset in range(start, done):
                line = used + offset + 1
                if body[offset].strip():
                    export.broken_lines.append(line)
                _add(export, line, _parse_line(body[offset], delimiter), body[offset],
                     columns, header, statuses, slash_dates, placeholders)
    except csv.Error as error:
        raise ReadError("%s is not a readable CSV (line %d: %s)"
                        % (os.path.basename(path), used + reader.line_num, error))
    return export
