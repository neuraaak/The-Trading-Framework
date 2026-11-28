"""Metrics recomputed from the journal: hand case and figures of the workstreams."""

from datetime import date
from decimal import Decimal as D
from pathlib import Path

import pytest
from fakes import daily_bars

from trading_framework.application.backtest import replay, run_backtest
from trading_framework.domain.metrics import exposure, performance
from trading_framework.domain.strategies import BuyAndHold, MovingAverage
from trading_framework.infrastructure.data.ev import EvExport
from trading_framework.infrastructure.data.touhid import TouhidExport
from trading_framework.infrastructure.execution.simulated import SimulatedBroker

DATA = Path(__file__).resolve().parents[1] / ".tmp" / "dukascopy"
MA20, BROKER = MovingAverage(20), SimulatedBroker()
local_data = pytest.mark.skipif(
    not (DATA / "XAUUSD_2025_daily_ohlcv.csv").exists(),
    reason="local data missing (.tmp/)",
)


def test_round_trip_computed_by_hand():
    # Buy at 110.30, then liquidate at 109.70: 0.60 USD of costs on 150 USD.
    bars = daily_bars([100] * 19 + [120, 110, 110, 110])
    journal = replay(bars, 21, MA20, BROKER, capital=D(150))["journal"]
    assert performance(journal, D(150)) == {
        "final_cash": D("149.40"),
        "return_pct": D("-0.4"),
        "max_drawdown_pct": D("0.4"),
        "round_trips": 1,
        "costs_usd": D("0.60"),
    }
    assert exposure(journal) == {"days_in_position": 2, "mean_exposure": 1}


def test_empty_journal_rejected():
    with pytest.raises(ValueError, match="no session"):
        performance([], D(150))


@pytest.mark.integration
@local_data
def test_2024_exposure_of_the_workstream():
    result = run_backtest(
        TouhidExport(DATA),
        date(2024, 1, 8),
        date(2024, 3, 11),
        date(2024, 12, 31),
        MA20,
        BROKER,
    )
    measured = exposure(result["journal"])
    assert measured["days_in_position"] == 167
    assert round(measured["mean_exposure"], 3) == D("0.660")


@pytest.mark.integration
@local_data
@pytest.mark.parametrize(
    ("strategy", "days", "mean"),
    [
        (MA20, 237, "0.760"),
        (BuyAndHold(1), 312, "1.000"),
        (BuyAndHold(D("0.66")), 312, "0.660"),
    ],
)
def test_2025_exposure_of_the_workstream(strategy, days, mean):
    result = run_backtest(
        TouhidExport(DATA),
        date(2024, 12, 9),
        date(2025, 1, 1),
        date(2025, 12, 31),
        strategy,
        BROKER,
    )
    measured = exposure(result["journal"])
    assert measured["days_in_position"] == days
    assert round(measured["mean_exposure"], 3) == D(mean)


@pytest.mark.integration
@pytest.mark.skipif(
    not (DATA / "ev-xauusd-2023.json.gz").exists(), reason="EV data missing"
)
def test_2020_2023_invested_days_of_the_workstream():
    expected = {2020: (201, 312), 2021: (164, 310), 2022: (150, 310), 2023: (175, 309)}
    source = EvExport(DATA)
    previous = source.year(2019)
    for year, (invested, quoted) in expected.items():
        current = source.year(year)
        journal = replay(previous[-20:] + current, 20, MA20, BROKER)["journal"]
        assert (exposure(journal)["days_in_position"], len(journal)) == (
            invested,
            quoted,
        )
        previous = current
