# ///////////////////////////////////////////////////////////////
# DOMAIN/MACRO - Macroeconomic series read as of their publication
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Macroeconomic series read as of their publication.

An observation dated d becomes readable at a later moment, its availability; a
bar reads the latest observation available at its first minute, so no decision
reads a value before it was published (docs/workstreams/macro-data.md).
"""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from bisect import bisect_right
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

# Local
from trading_framework.domain.market import Bar

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

type Observations = Sequence[tuple[date, Decimal | None]]


# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////


@dataclass(frozen=True)
class Published:
    """Observations with the moment each one becomes readable, in time order."""

    available: list[datetime]
    dates: list[date]
    values: list[Decimal]

    def at(self, moment: datetime) -> tuple[date, Decimal] | None:
        """The date and value of the latest observation readable at `moment`."""
        i = bisect_right(self.available, moment) - 1
        return (self.dates[i], self.values[i]) if i >= 0 else None


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def _midnight(day: date) -> datetime:
    return datetime(day.year, day.month, day.day, tzinfo=UTC)


def _published(rows: list[tuple[date, Decimal]], days: list[date]) -> Published:
    return Published(
        [_midnight(day) for day in days],
        [day for day, _ in rows],
        [value for _, value in rows],
    )


def after_business_days(observations: Observations, n: int = 2) -> Published:
    """Readable from 00:00 UTC on the `n`-th business day after the observation.

    The business days are the dates with a value, and every weekday after the
    last one; a date without a value, a holiday, is skipped.
    """
    rows = [(day, value) for day, value in observations if value is not None]
    business = [day for day, _ in rows]
    day = business[-1] if business else date.min
    while len(business) < len(rows) + n:
        day += timedelta(days=1)
        if day.weekday() < 5:
            business.append(day)
    return _published(rows, business[n:])


def next_day(observations: Observations) -> Published:
    """Readable from 00:00 UTC on the day after the observation."""
    rows = [(day, value) for day, value in observations if value is not None]
    return _published(rows, [day + timedelta(days=1) for day, _ in rows])


def first_minute(bar: Bar) -> datetime:
    """The first minute of an intraday bar, or 00:00 UTC of a daily one."""
    return bar.time or _midnight(bar.day)


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = [
    "Observations",
    "Published",
    "after_business_days",
    "first_minute",
    "next_day",
]
