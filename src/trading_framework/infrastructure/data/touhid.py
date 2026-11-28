# ///////////////////////////////////////////////////////////////
# DATA/TOUHID - Daily XAU/USD exports by Touhid-HZ (Dukascopy quotes, mid prices, UTC)
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Daily XAU/USD exports by Touhid-HZ (Dukascopy quotes, mid prices, UTC)."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import csv
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

# Local
from trading_framework.domain.market import Bar
from trading_framework.infrastructure.data.sources import source_for

# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////


@dataclass(frozen=True)
class TouhidExport:
    folder: Path

    def bars(self, start: date, end: date) -> list[Bar]:
        if start > end:
            raise ValueError("The period starts after its end")
        years = range(start.year, end.year + 1)
        sources = [source_for("touhid", year) for year in years]
        bars = []
        for source in sources:
            path = self.folder / source["file"]
            with path.open(encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f):
                    bar = _bar(row, start, end)
                    if bar is not None:
                        bars.append(bar)
        closures = {day for source in sources for day in source["closures"]}
        calendar = (start + timedelta(days=i) for i in range((end - start).days + 1))
        expected = [d for d in calendar if d.weekday() != 5 and d not in closures]
        if [bar.day for bar in bars] != expected:
            raise ValueError("UTC calendar incomplete, out of order or duplicated")
        return bars


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def _bar(row: dict[str, str], start: date, end: date) -> Bar | None:
    day = date.fromisoformat(row["date"])
    if not start <= day <= end:
        return None
    open_, high, low, close = (
        Decimal(row[key]) for key in ("open", "high", "low", "close")
    )
    if not (
        0 < low <= min(open_, close) <= max(open_, close) <= high
        and high.is_finite()
        and int(row["ticks"]) > 0
    ):
        raise ValueError(f"Invalid candle on {day}")
    return Bar(day, open_, close)


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["TouhidExport"]
