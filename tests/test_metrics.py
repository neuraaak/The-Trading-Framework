# ///////////////////////////////////////////////////////////////
# TEST_METRICS
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Metrics recomputed from the journal: hand case and figures of the workstreams."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from datetime import date
from decimal import Decimal as D
from pathlib import Path

# Third-party
import pytest
from fakes import FlatBroker, daily_bars

# Local
from trading_framework.application.backtest import replay, run_backtest
from trading_framework.domain.metrics import (
    exposure,
    performance,
    returns,
    risk_adjusted,
    trade_results,
    trade_statistics,
)
from trading_framework.domain.strategies import BuyAndHold, MovingAverage
from trading_framework.infrastructure.data.ev import EvExport
from trading_framework.infrastructure.data.touhid import TouhidExport
from trading_framework.infrastructure.execution.simulated import SimulatedBroker

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

DATA = Path(__file__).resolve().parents[1] / ".tmp" / "dukascopy"
MA20, BROKER = MovingAverage(20), SimulatedBroker()
local_data = pytest.mark.skipif(
    not (DATA / "XAUUSD_2025_daily_ohlcv.csv").exists(),
    reason="local data missing (.tmp/)",
)


# ///////////////////////////////////////////////////////////////
# TESTS
# ///////////////////////////////////////////////////////////////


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


def hold_one_ounce(prices):
    # 100 USD buy one ounce at the first open: the value is then the close.
    bars = daily_bars(prices)
    return replay(bars, 1, BuyAndHold(1), FlatBroker(), capital=D(100))["journal"]


def test_sharpe_computed_by_hand():
    # Returns 0, +10 %, +10 %, 0: mean 0.05, sample deviation 0.05 * sqrt(4/3).
    journal = hold_one_ounce(["100", "100", "110", "121", "121"])
    assert returns(journal, D(100)) == [0, D("0.1"), D("0.1"), 0]
    ratios = risk_adjusted(journal, D(100), periods_per_year=4)
    # Per session sqrt(3)/2, times sqrt(4) to annualise.
    assert round(ratios["sharpe"], 20) == round(D(3).sqrt(), 20)
    assert ratios["sortino"] is None


def test_sortino_computed_by_hand():
    # Returns 0, +10 %, -10 %, +10 %: mean 0.025, downside sqrt(0.01 / 4) = 0.05.
    journal = hold_one_ounce(["100", "100", "110", "99", "108.9"])
    ratios = risk_adjusted(journal, D(100), periods_per_year=4)
    assert ratios["sortino"] == 1
    assert round(ratios["sharpe"] ** 2, 20) == round(D(3) / 11, 20)


def test_flat_value_has_no_ratio():
    journal = hold_one_ounce(["100"] * 4)
    assert risk_adjusted(journal, D(100), 252) == {"sharpe": None, "sortino": None}


def test_trades_computed_by_hand():
    # MA3, 0.25 USD per execution: buy 12.25, sell 12.75, then buy 12.25, sell 10.75.
    prices = [10, 10, 10, 11, 12, 13, 14, 13, 13, 14, 12, 11, 11]
    journal = replay(
        daily_bars(prices), 3, MovingAverage(3), FlatBroker(D("0.25")), D(100)
    )["journal"]
    assert trade_results(journal, D(100)) == [D("0.5"), D("-1.5")]
    assert trade_statistics(journal, D(100)) == {
        "trades": 2,
        "win_rate_pct": 50,
        "profit_factor": D(1) / 3,
        "expectancy_usd": D("-0.5"),
    }


def test_trade_closed_by_the_final_liquidation():
    # Bought at the last open for 100.50, sold at its close for 99.50.
    bars = daily_bars(["100", "100"])
    journal = replay(bars, 1, BuyAndHold(1), FlatBroker(D("0.5")), D(101))["journal"]
    assert trade_statistics(journal, D(101)) == {
        "trades": 1,
        "win_rate_pct": 0,
        "profit_factor": 0,
        "expectancy_usd": -1,
    }


def test_no_trade_has_no_statistic():
    journal = replay(daily_bars([100] * 5), 1, BuyAndHold(0), FlatBroker())["journal"]
    assert trade_statistics(journal, D(5000)) == {
        "trades": 0,
        "win_rate_pct": None,
        "profit_factor": None,
        "expectancy_usd": None,
    }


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
