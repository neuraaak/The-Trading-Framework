# ///////////////////////////////////////////////////////////////
# EXPERIMENTS/MACRO_DATA
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Acceptance checks C1, C2 and C4 of the macroeconomic series."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import argparse
import json
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

# Local
from trading_framework.domain.macro import after_business_days, first_minute, next_day
from trading_framework.infrastructure.data import collect
from trading_framework.infrastructure.data.jforex import JForexTicks, lock_of
from trading_framework.infrastructure.data.macro import read_ecb, read_fred
from trading_framework.infrastructure.data.sources import SOURCES

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

FIRST, LAST = date(2019, 1, 1), date(2025, 12, 31)
SESSIONS = date(2020, 1, 1), date(2025, 12, 31)
RANGES = {"M1": (Decimal(-3), Decimal(5)), "M2": (Decimal("0.8"), Decimal("1.6"))}
MAX_AGE = 6


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def easter(year):
    """Gregorian Easter Sunday (anonymous algorithm)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    month, day = divmod(h + m - 7 * n + 114, 31)
    return date(year, month, day + 1)


def target_closures(year):
    """TARGET closing days: New Year, Good Friday, Easter Monday, 1 May, 25-26 Dec."""
    sunday = easter(year)
    days = [date(year, 1, 1), sunday - timedelta(days=2), sunday + timedelta(days=1)]
    return {*days, date(year, 5, 1), date(year, 12, 25), date(year, 12, 26)}


def _nth(year, month, n, weekday=0):
    """The n-th weekday of the month, Monday by default, or its last for n = -1."""
    if n > 0:
        first = date(year, month, 1)
        return first + timedelta(days=(weekday - first.weekday()) % 7, weeks=n - 1)
    last = date(year, month + 1, 1) - timedelta(days=1)
    return last - timedelta(days=(last.weekday() - weekday) % 7)


def us_holidays(year):
    """Federal holidays, moved to Friday or Monday off a weekend, and Good Friday:
    the days the US bond market may close. Juneteenth counts from 2022.
    """
    days = [
        date(year, 1, 1),
        _nth(year, 1, 3),
        _nth(year, 2, 3),
        easter(year) - timedelta(days=2),
        _nth(year, 5, -1),
        date(year, 7, 4),
        _nth(year, 9, 1),
        _nth(year, 10, 2),
        date(year, 11, 11),
        _nth(year, 11, 4, weekday=3),  # Thanksgiving
        date(year, 12, 25),
        *([date(year, 6, 19)] if year >= 2022 else []),
    ]
    shift = {5: -1, 6: 1}
    return {day + timedelta(days=shift.get(day.weekday(), 0)) for day in days}


def weekdays(first, last):
    days = (first + timedelta(days=n) for n in range((last - first).days + 1))
    return {day for day in days if day.weekday() < 5}


def fingerprints(folder):
    """C1: both files match their pin, and a copy with one byte changed does not."""
    report = {}
    for name in ("fred-dfii10", "ecb-eurusd"):
        content = (folder / SOURCES[name]["file"]).read_bytes()
        collect.verify(content, SOURCES[name])
        try:
            collect.verify(content[:-1] + b"0", SOURCES[name])
            refused = False
        except collect.FingerprintMismatch:
            refused = True
        report[name] = {"sha256": SOURCES[name]["sha256"], "modified_refused": refused}
    report["met"] = all(r["modified_refused"] for r in report.values())
    return report


def content(real, euro):
    """C2: weekdays only, values in range, missing days only holidays."""
    low, high = RANGES["M1"]
    m1 = [value for _, value in real if value is not None]
    empty = [day for day, value in real if value is None]
    holidays = set().union(*(us_holidays(y) for y in range(FIRST.year, LAST.year + 1)))
    m1_report = {
        "rows": len(real),
        "values": len(m1),
        "range": [min(m1), max(m1)],
        "weekdays_only": all(day.weekday() < 5 for day, _ in real),
        # From the first row: the file starts on 2 January 2019, after a holiday.
        "every_weekday_listed": {d for d, _ in real} == weekdays(real[0][0], LAST),
        "days_without_value": [str(day) for day in empty],
        "days_without_value_per_year": dict(
            sorted(Counter(d.year for d in empty).items())
        ),
        "without_value_only_us_holidays": set(empty) <= holidays,
    }
    m1_report["met"] = (
        low <= min(m1)
        and max(m1) <= high
        and m1_report["weekdays_only"]
        and m1_report["every_weekday_listed"]
        and m1_report["without_value_only_us_holidays"]
    )
    low, high = RANGES["M2"]
    m2 = [value for _, value in euro if value is not None]
    missing = sorted(weekdays(FIRST, LAST) - {day for day, _ in euro})
    closures = set().union(
        *(target_closures(y) for y in range(FIRST.year, LAST.year + 1))
    )
    m2_report = {
        "rows": len(euro),
        "range": [min(m2), max(m2)],
        "weekdays_only": all(day.weekday() < 5 for day, _ in euro),
        "every_value_present": len(m2) == len(euro),
        "missing_weekdays": [str(day) for day in missing],
        "missing_only_target_closures": set(missing) <= closures,
    }
    m2_report["met"] = (
        low <= min(m2)
        and max(m2) <= high
        and m2_report["weekdays_only"]
        and m2_report["every_value_present"]
        and m2_report["missing_only_target_closures"]
    )
    return {
        "M1": m1_report,
        "M2": m2_report,
        "met": m1_report["met"] and m2_report["met"],
    }


def coverage(bars, published):
    """C4: the age of the value each daily session reads, per year."""
    report = {}
    for name, series in published.items():
        ages, missing, oldest = {}, 0, None
        for bar in bars:
            read = series.at(first_minute(bar))
            if read is None:
                missing += 1
                continue
            age = (bar.day - read[0]).days
            ages.setdefault(bar.day.year, Counter())[age] += 1
            if oldest is None or age > oldest[0]:
                oldest = (age, bar.day, read[0])
        report[name] = {
            "sessions_without_value": missing,
            "max_age_days": oldest[0] if oldest else None,
            "oldest": [str(day) for day in oldest[1:]] if oldest else None,
            "ages_per_year": {
                str(y): dict(sorted(c.items())) for y, c in sorted(ages.items())
            },
        }
        report[name]["met"] = (
            not missing and oldest is not None and oldest[0] <= MAX_AGE
        )
    report["sessions"] = len(bars)
    report["met"] = all(report[name]["met"] for name in published)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="local data folder (.tmp/dukascopy)")
    parser.add_argument("store", type=Path, help="tick store (<data home>/XAUUSD)")
    args = parser.parse_args()
    real = read_fred(args.folder / SOURCES["fred-dfii10"]["file"], "DFII10")
    euro = read_ecb(args.folder / SOURCES["ecb-eurusd"]["file"], "EXR.D.USD.EUR.SP00.A")
    bars = JForexTicks(args.store, lock_of(args.store)).bars(*SESSIONS)
    published = {"M1": after_business_days(real), "M2": next_day(euro)}
    report = {
        "C1_fingerprints": fingerprints(args.folder),
        "C2_content": content(real, euro),
        "C4_coverage": coverage(bars, published),
    }
    print(json.dumps(report, default=str, indent=2))


# ///////////////////////////////////////////////////////////////
# MAIN ENTRY POINT
# ///////////////////////////////////////////////////////////////

if __name__ == "__main__":
    main()
