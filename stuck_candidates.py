#!/usr/bin/env python3
"""Find stuck candidates in an applicant export. See README.md."""
import argparse
import datetime
import sys
from pathlib import Path

if sys.version_info < (3, 8):
    sys.exit("This tool needs Python 3.8 or newer. See README.md.")

from stuck import config, drafts, reader, records, report, rules

HERE = Path(__file__).resolve().parent


def _date(text):
    try:
        return datetime.datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        raise argparse.ArgumentTypeError("use YYYY-MM-DD, for example 2026-12-01")


def _new_folder(parent, name):
    """A folder that did not exist before, so old drafts are never mixed in."""
    parent.mkdir(parents=True, exist_ok=True)
    folder, number = parent / name, 1
    while True:
        try:
            folder.mkdir()
            return folder
        except FileExistsError:
            number += 1
            folder = parent / ("%s-%d" % (name, number))


def process(csv_path, as_of, config_path, out):
    """Read the export and write the results. Returns (result, report path, drafts)."""
    cfg = config.load(config_path)
    export = reader.read(csv_path, cfg.slash_dates, set(cfg.limits) | cfg.closed,
                         cfg.placeholders)
    result = rules.evaluate(records.merge(export.rows, as_of, cfg), export, as_of, cfg)
    folder = _new_folder(Path(out), as_of.isoformat())
    page = folder / "report.html"
    messages = drafts.compose_all(result, as_of, cfg)
    written = drafts.write(result, as_of, cfg, folder, messages)
    page.write_text(report.render(result, as_of, Path(csv_path).name, messages,
                                  {name: path.name for name, path, _ in written}),
                    encoding="utf-8", errors="replace")
    return result, page, written


def main(argv=None):
    parser = argparse.ArgumentParser(description="List stuck candidates for each hiring manager.")
    parser.add_argument("csv", help="the applicant export")
    parser.add_argument("--as-of", type=_date, default=datetime.date.today(),
                        help="count days up to this date (default: today)")
    parser.add_argument("--config", default=HERE / "config.ini", help="settings file")
    parser.add_argument("--out", default=HERE / "out", help="folder for results")
    args = parser.parse_args(argv)

    try:
        result, page, written = process(args.csv, args.as_of, args.config, args.out)
    except (config.ConfigError, reader.ReadError) as error:
        print("Error: %s" % error, file=sys.stderr)
        return 1
    except OSError as error:
        print("Error: could not write results: %s" % error, file=sys.stderr)
        return 1

    for warning in result.notices + result.warnings:
        print("WARNING: %s" % warning)
    if result.broken_lines:
        print("WARNING: unclosed quote or broken row on line(s) %s"
              % ", ".join(map(str, result.broken_lines)))
    print("Rows read: %d" % result.rows_read)
    print("Blank lines skipped: %d" % result.blank_lines)
    print("  " + ", ".join("%s: %d" % (c, result.counts[c]) for c in rules.CATEGORIES))
    print("Flagged for checking: %d" % len(result.flagged))
    print("Report: %s" % page)
    for name, path, has_address in written:
        print("Draft for %s: %s%s" % (name, path, "" if has_address else "  (no email address in config.ini)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
