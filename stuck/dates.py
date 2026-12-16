"""Parse the date formats seen in exports."""
import datetime
import re

_YEAR_FIRST = re.compile(r"(\d{4})([-/])(\d{1,2})\2(\d{1,2})$")
_NUMERIC = re.compile(r"(\d{1,2})([-/])(\d{1,2})\2(\d{4}|\d{2})$")
_DAY_MONTH = re.compile(r"(\d{1,2})[ -]([A-Za-z]{3,9})[ -](\d{4})$")
_MONTH_DAY = re.compile(r"([A-Za-z]{3,9})\.? (\d{1,2}),? (\d{4})$")
_TIME = re.compile(r"(?:,|\s+at)?(?:\s+|(?<=\d)T)\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?"
                   r"\s*(?:[ap]\.?m\.?)?\s*(?:z|utc|[+-]\d{2}:?\d{2})?$", re.IGNORECASE)
_MONTHS = ("january february march april may june july august "
           "september october november december").split()


def _month(word):
    word = word.lower()
    for number, name in enumerate(_MONTHS, 1):
        if word in (name, name[:3]) or (name == "september" and word == "sept"):
            return number
    return None


def _without_time(text):
    return _TIME.sub("", " ".join(text.split()))


def _date(year, month, day):
    if month is None:
        return None
    try:
        return datetime.date(year, month, day)
    except ValueError:
        return None


def parse(text, slash_dates="mdy"):
    """Return a date, or None if the text is blank or unreadable. Any time is dropped."""
    text = _without_time(text)
    match = _YEAR_FIRST.match(text)
    if match:
        return _date(int(match.group(1)), int(match.group(3)), int(match.group(4)))
    match = _NUMERIC.match(text)
    if match:
        first, second = int(match.group(1)), int(match.group(3))
        year = int(match.group(4))
        year += 2000 if len(match.group(4)) == 2 else 0
        month, day = (first, second) if slash_dates == "mdy" else (second, first)
        return _date(year, month, day)
    match = _DAY_MONTH.match(text)
    if match:
        return _date(int(match.group(3)), _month(match.group(2)), int(match.group(1)))
    match = _MONTH_DAY.match(text)
    if match:
        return _date(int(match.group(3)), _month(match.group(1)), int(match.group(2)))
    return None


def show(date):
    """The one date style used in reports and emails: 1 Dec 2026."""
    return "%d %s %d" % (date.day, _MONTHS[date.month - 1][:3].title(), date.year)


def only_other_order(text, slash_dates="mdy"):
    """True if a numeric date is impossible as configured but fine the other way round."""
    match = _NUMERIC.match(_without_time(text))
    if not match:
        return False
    first, second = int(match.group(1)), int(match.group(3))
    if slash_dates == "dmy":
        first, second = second, first
    return 12 < first <= 31 and 1 <= second <= 12
