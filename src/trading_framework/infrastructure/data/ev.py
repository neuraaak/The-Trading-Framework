# ///////////////////////////////////////////////////////////////
# DATA/EV
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Yearly D1 XAU/USD files by EV Trading Labs (Dukascopy quotes, bid and ask, UTC)."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import gzip
import json
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

# Local
from trading_framework.domain.market import Bar
from trading_framework.infrastructure.data.sources import source_for

# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////


@dataclass(frozen=True)
class EvExport:
    folder: Path

    def bars(self, start: date, end: date) -> list[Bar]:
        if start > end:
            raise ValueError("The period starts after its end")
        years = range(start.year, end.year + 1)
        return [
            bar for year in years for bar in self.year(year) if start <= bar.day <= end
        ]

    def year(self, year: int) -> list[Bar]:
        """Whole year at bid/ask mid price, its calendar checked."""
        source = source_for("ev", year)
        with gzip.open(self.folder / source["file"], "rt", encoding="utf-8") as f:
            quotes = json.load(f, parse_float=Decimal)
        bars = []
        for q in quotes:
            day = datetime.fromtimestamp(q["ts"], UTC).date()
            for side in ("", "a"):
                o, h, low, c = (q[side + key] for key in "ohlc")
                if not 0 < low <= min(o, c) <= max(o, c) <= h:
                    raise ValueError(f"Inconsistent prices on {day}")
            if q["ts"] % 86400 or q["v"] <= 0 or q["ao"] < q["o"] or q["ac"] < q["c"]:
                raise ValueError(f"Inconsistent quote on {day}")
            bars.append(Bar(day, (q["ao"] + q["o"]) / 2, (q["ac"] + q["c"]) / 2))
        first, after = date(year, 1, 1), date(year + 1, 1, 1)
        calendar = (first + timedelta(days=i) for i in range((after - first).days))
        expected = [
            d for d in calendar if d.weekday() != 5 and d not in source["closures"]
        ]
        if [bar.day for bar in bars] != expected:
            raise ValueError(
                f"Calendar incomplete, duplicated or out of order in {year}"
            )
        return bars


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["EvExport"]
