"""Load and check config.ini. Also the single source of stage order and closed statuses."""
import configparser
import re

EMAIL = re.compile(r"[^@\s,;<>\"()]+@[^@\s,;<>\"()]+\.[^@\s,;<>\"()]+$")


PLACEHOLDER_EMAILS = "noemail@noemail.com, none@none.com, n/a, na, none"


class ConfigError(Exception):
    pass


def key(text):
    """Comparison form of a name, status or job: case and spacing do not matter."""
    return " ".join(str(text).split()).casefold()


class Config:
    def __init__(self, limits, closed, slash_dates, stale_days, emails, future_days, placeholders):
        self.limits = limits            # status key -> days, in stage order
        self.closed = closed            # set of status keys
        self.slash_dates = slash_dates  # "mdy" or "dmy"
        self.stale_days = stale_days
        self.emails = emails            # manager key -> address
        self.future_days = future_days  # how far ahead an interview may be booked
        self.placeholders = placeholders  # what people type when there is no email
        self._rank = {status: i for i, status in enumerate(limits)}

    def is_known(self, status):
        return key(status) in self.limits or key(status) in self.closed

    def plausible_date(self, status, date, as_of):
        """A future date only makes sense for an interview booked reasonably soon."""
        if date is None or date <= as_of:
            return True
        return key(status) == "interview scheduled" and (date - as_of).days <= self.future_days

    def stage(self, status):
        """Position in the hiring process. Closed is furthest; None if unknown."""
        k = key(status)
        if k in self.closed:
            return len(self.limits)
        return self._rank.get(k)


def _whole_number(text, what):
    if not re.match(r"\d+$", text.strip()):
        raise ConfigError("%s must be a whole number, not '%s'" % (what, text))
    return int(text)


def load(path):
    parser = configparser.ConfigParser(interpolation=None, delimiters=("=",))
    parser.optionxform = str
    try:
        with open(path, encoding="utf-8-sig") as handle:
            parser.read_file(handle)
    except OSError as error:
        raise ConfigError("Cannot open settings file %s: %s" % (path, error.strerror))
    except (configparser.Error, UnicodeDecodeError) as error:
        raise ConfigError("Settings file %s is not valid: %s" % (path, error))

    for section in ("limits", "closed", "settings"):
        if not parser.has_section(section):
            raise ConfigError("Settings file is missing the [%s] section" % section)

    limits = {}
    for name, value in parser.items("limits"):
        if key(name) in limits:
            raise ConfigError("'%s' is listed twice under [limits]" % name)
        limits[key(name)] = _whole_number(value, "Limit for '%s'" % name)

    closed = {key(s) for s in parser.get("closed", "statuses", fallback="").split(",") if s.strip()}
    both = closed & set(limits)
    if both:
        raise ConfigError("Listed as both open and closed: %s" % ", ".join(sorted(both)))

    slash = parser.get("settings", "slash_dates", fallback="mdy").strip().lower()
    if slash not in ("mdy", "dmy"):
        raise ConfigError("slash_dates must be mdy or dmy")
    stale = _whole_number(parser.get("settings", "stale_export_days", fallback="14"),
                          "stale_export_days")

    future = _whole_number(parser.get("settings", "future_interview_days", fallback="60"),
                           "future_interview_days")

    typed = parser.get("settings", "placeholder_emails", fallback=PLACEHOLDER_EMAILS)
    placeholders = {key(value) for value in typed.split(",") if value.strip()}

    emails = {}
    if parser.has_section("managers"):
        for name, address in parser.items("managers"):
            address = address.strip()
            if not address:
                continue
            if not EMAIL.match(address):
                raise ConfigError("Email for %s does not look right: %s" % (name, address))
            emails[key(name)] = address

    return Config(limits, closed, slash, stale, emails, future, placeholders)
