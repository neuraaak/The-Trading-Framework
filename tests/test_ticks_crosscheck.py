# ///////////////////////////////////////////////////////////////
# TEST_TICKS_CROSSCHECK
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Imported tick days against the Touhid-HZ daily candles of the same quotes."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import csv
from datetime import date
from decimal import Decimal
from pathlib import Path

# Third-party
import pytest

# Local
from trading_framework.infrastructure.data.home import data_home
from trading_framework.infrastructure.data.jforex import JForexTicks, load_lock, lock_of

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

ROOT = Path(__file__).resolve().parents[1]
STORE = data_home() / "XAUUSD"
LOCK = lock_of(STORE)
DATA = ROOT / ".tmp" / "dukascopy"
TOLERANCE = Decimal("0.001")  # Touhid-HZ rounds its mid prices to 3 decimals


# ///////////////////////////////////////////////////////////////
# HELPERS
# ///////////////////////////////////////////////////////////////


def touhid(year):
    path = DATA / f"XAUUSD_{year}_daily_ohlcv.csv"
    with path.open(encoding="utf-8-sig", newline="") as f:
        return {date.fromisoformat(row["date"]): row for row in csv.DictReader(f)}


# ///////////////////////////////////////////////////////////////
# TESTS
# ///////////////////////////////////////////////////////////////


@pytest.mark.integration
@pytest.mark.skipif(not STORE.exists(), reason="no tick imported in the data folder")
@pytest.mark.parametrize("year", [2024, 2025])
def test_tick_days_match_touhid(year):
    days = [day for day in load_lock(LOCK) if day.year == year]
    if not days:
        pytest.skip(f"no {year} tick day in the lock")
    candles, counts = touhid(year), load_lock(LOCK)
    source = JForexTicks(STORE, LOCK)
    for day in days:
        # Same calendar: a day without ticks is a day without a candle.
        assert (counts[day][0] > 0) == (day in candles), day
        if not counts[day][0]:
            continue
        [bar] = source.bars(day, day)
        row = candles[day]
        assert int(row["ticks"]) == counts[day][0], day
        assert abs(bar.open - Decimal(row["open"])) <= TOLERANCE, day
        assert abs(bar.close - Decimal(row["close"])) <= TOLERANCE, day
