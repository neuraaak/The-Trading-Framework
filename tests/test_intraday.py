# ///////////////////////////////////////////////////////////////
# TEST_INTRADAY
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Four-hour bars cut at the session edges, carry per session and the new limits."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal as D

# Third-party
import polars as pl

# Local
from fakes import FlatBroker, InMemoryBarSource

from trading_framework.application.backtest import replay
from trading_framework.application.campaign import campaign
from trading_framework.application.walk_forward import grid_selector, yearly_folds
from trading_framework.domain.market import Bar, IntradayBar
from trading_framework.domain.metrics import performance, session_closes
from trading_framework.domain.risk import RiskManager
from trading_framework.domain.strategies import BuyAndHold
from trading_framework.infrastructure.data.jforex import MID, intraday_bars
from trading_framework.infrastructure.execution.simulated import (
    CostModel,
    SimulatedBroker,
)

# ///////////////////////////////////////////////////////////////
# HELPERS
# ///////////////////////////////////////////////////////////////


def minutes(start, end, skip=()):
    """One M1 bar a minute from `start` to `end` excluded, minus the `skip` ranges;
    each minute's mid and spread is its index.
    """
    times, t = [], start
    while t < end:
        if not any(a <= t < b for a, b in skip):
            times.append(t)
        t += timedelta(minutes=1)
    n = [D(i) for i in range(len(times))]
    return pl.DataFrame(
        {
            "time": times,
            **{k: pl.Series(n, dtype=MID) for k in ("open", "high", "low", "close")},
            "spread": [float(i) for i in range(len(times))],
        }
    )


def at(day, hour, minute=0):
    return datetime(2024, 1, day, hour, minute, tzinfo=UTC)


def sessions(*closes_per_session, first=date(2024, 1, 1)):
    """Intraday bars, one list of closes per session, one session a day; each close
    is also the bar's open.
    """
    bars = []
    for n, closes in enumerate(closes_per_session):
        day = first + timedelta(days=n)
        for i, close in enumerate(closes):
            time = datetime(day.year, day.month, day.day, 4 * i, tzinfo=UTC)
            last = i == len(closes) - 1
            bars.append(IntradayBar(day, D(close), D(close), time, last))
    return bars


FLAT = RiskManager(flat_overnight=True)


def scripted(*targets):
    return lambda history: targets[len(history) - 1]


def run(bars, strategy, broker=None, capital=D(1000), **limits):
    broker = broker or FlatBroker()
    return replay(bars, 1, strategy, broker, capital, RiskManager(**limits))


def actions(result):
    return [(line["order"]["action"], line.get("risk")) for line in result["journal"]]


# ///////////////////////////////////////////////////////////////
# BARS
# ///////////////////////////////////////////////////////////////


def test_four_hour_windows_are_cut_at_the_daily_pause():
    # Monday 16:00 to Tuesday 02:00, pause 22:00-23:00, a data hole at 17:00-18:00.
    frame = minutes(
        at(1, 16), at(2, 2), skip=[(at(1, 22), at(1, 23)), (at(1, 17), at(1, 18))]
    )
    bars = intraday_bars(frame, "4h")
    assert bars["first"].to_list() == [at(1, 16), at(1, 20), at(1, 23), at(2, 0)]
    assert bars["minutes"].to_list() == [180, 120, 60, 120]
    assert bars["last_of_session"].to_list() == [False, True, False, True]
    assert bars["day"].to_list() == [
        date(2024, 1, 1),
        date(2024, 1, 1),
        date(2024, 1, 2),
        date(2024, 1, 2),
    ]
    # Open and close are the first and last minute, and so are their spreads.
    assert bars["open"].to_list() == [D(0), D(180), D(300), D(360)]
    assert bars["close"].to_list() == [D(179), D(299), D(359), D(479)]
    assert bars["open_spread"].to_list() == [0, 180, 300, 360]
    assert bars["close_spread"].to_list() == [179, 299, 359, 479]


def test_a_gap_outside_the_pause_window_keeps_the_session():
    frame = minutes(at(1, 8), at(1, 16), skip=[(at(1, 10), at(1, 11))])
    bars = intraday_bars(frame, "4h")
    assert bars["last_of_session"].to_list() == [False, True]


def test_the_broker_reads_the_spread_of_the_intraday_bar():
    bar = IntradayBar(date(2024, 1, 2), D(100), D(101), at(1, 23), False)
    broker = SimulatedBroker(
        CostModel(slippage=D(0)), {at(1, 23): (D("0.4"), D("0.2"))}
    )
    result = run([bar, bar], scripted(1), broker)
    assert result["journal"][0]["order"]["unit_cost"] == D("0.2")  # half the spread


# ///////////////////////////////////////////////////////////////
# CARRY AND SESSION CLOSES
# ///////////////////////////////////////////////////////////////


def test_carry_is_charged_only_at_the_last_bar_of_a_session():
    costs = CostModel(spread=D(0), slippage=D(0), annual_financing=D("0.365"))
    bars = sessions([100, 100, 100], [100, 100])
    result = run(bars, scripted(1, 1, 1, 1), SimulatedBroker(costs))
    charged = [line.get("financing") for line in result["journal"]]
    assert charged == [None, D("0.1"), None, None]  # 100 x 0.365 / 365, one night


def test_the_journal_marks_the_session_closes():
    result = run(sessions([100, 100, 100], [100, 100]), scripted(1, 1, 1, 1))
    journal = result["journal"]
    assert [line["session_close"] for line in journal] == [False, True, False, True]
    assert journal[0]["time"] == datetime(2024, 1, 1, 4, tzinfo=UTC)
    assert len(session_closes(journal)) == 2


def test_drawdown_is_read_at_session_closes_and_reported_over_bars():
    # One ounce from 100: a low of 80 inside the first session, back to 100 at its close.
    result = run(
        sessions([100, 100, 80, 100], [100]), scripted(1, 1, 1, 1), capital=D(100)
    )
    measured = performance(result["journal"], D(100))
    assert measured["max_drawdown_pct"] == 0
    assert measured["max_drawdown_bars_pct"] == 20


def test_daily_bars_keep_their_journal_keys():
    bars = [Bar(date(2024, 1, d), D(100), D(100)) for d in (1, 2, 3)]
    line = run(bars, scripted(1, 1))["journal"][0]
    assert "time" not in line
    assert "session_close" not in line
    assert "max_drawdown_bars_pct" not in performance(
        run(bars, scripted(1, 1))["journal"], D(1000)
    )


# ///////////////////////////////////////////////////////////////
# FLAT OVERNIGHT
# ///////////////////////////////////////////////////////////////


def test_flat_overnight_exits_at_the_last_close_of_each_session():
    costs = CostModel(spread=D(0), slippage=D(0), annual_financing=D("0.365"))
    bars = sessions([100, 101, 102], [103, 104, 105])
    result = run(
        bars, scripted(1, 1, 1, 1, 1), SimulatedBroker(costs), flat_overnight=True
    )
    journal = result["journal"]
    assert journal[1]["liquidation"]["price"] == D(102)
    assert journal[1]["liquidation"]["reason"] == "flat overnight"
    assert all(line["position"] == 0 for line in session_closes(journal))
    assert all("financing" not in line for line in journal)
    assert journal[2]["order"]["action"] == "buy"  # entries resume at the next session
    assert performance(journal, D(1000))["round_trips"] == 2


# ///////////////////////////////////////////////////////////////
# DAILY LOSS LIMIT
# ///////////////////////////////////////////////////////////////


def test_daily_loss_limit_exits_and_blocks_until_the_next_session():
    # 200 USD, one ounce from 100: the close of 80 leaves 180, 10 % below the last
    # session close of 200. Sold at the next open, flat to the session's end.
    bars = sessions([100], [100, 80, 79, 78], [90, 91])
    result = run(
        bars, scripted(1, 1, 1, 1, 1, 1), capital=D(200), max_daily_loss=D("0.10")
    )
    assert actions(result) == [
        ("buy", None),
        ("hold", None),
        ("sell", "daily loss limit"),
        ("hold", "daily loss limit"),
        ("buy", None),
        ("hold", None),
    ]
    assert result["journal"][2]["order"]["price"] == D(79)


def test_a_value_above_the_daily_loss_limit_keeps_the_position():
    bars = sessions([100], [100, D("80.01"), 81], [81])
    result = run(bars, scripted(1, 1, 1, 1), capital=D(200), max_daily_loss=D("0.10"))
    assert [a for a, _ in actions(result)] == ["buy", "hold", "hold", "hold"]


def test_without_the_new_limits_nothing_changes():
    bars = sessions([100], [100, 80, 79], [90])
    result = run(bars, scripted(1, 1, 1, 1), capital=D(200))
    assert all("risk" not in line for line in result["journal"])
    assert all("liquidation" not in line for line in result["journal"][:-1])


# ///////////////////////////////////////////////////////////////
# SELECTION AND CAMPAIGNS
# ///////////////////////////////////////////////////////////////


def test_the_selection_replays_its_training_under_the_risk_rules():
    # Held through, buy-and-hold makes one trade; flat overnight, one a session.
    bars = sessions([100, 101], [102, 101], [103, 104], [102, 105])
    candidates = [BuyAndHold(1)]
    held = grid_selector(candidates, FlatBroker(), 1, min_trades=3)
    flat = grid_selector(candidates, FlatBroker(), 1, min_trades=3, risk=FLAT)
    assert held(bars) == BuyAndHold(0)  # one trade: not eligible
    assert flat(bars) == BuyAndHold(1)


def test_a_campaign_applies_the_risk_rules_to_the_strategy_only():
    days = [
        sessions([100 + d, 101 + d], first=date(2023, 1, 1) + timedelta(days=d))
        for d in range(0, 730, 1)
    ]
    source = InMemoryBarSource([bar for day in days for bar in day])
    folds = yearly_folds(2024, 2024)
    broker = SimulatedBroker(
        CostModel(spread=D(0), slippage=D(0), annual_financing=D("0.05"))
    )
    [row] = campaign(source, folds, lambda _: BuyAndHold(1), broker, risk=FLAT)
    assert row["strategy"]["financing_usd"] == 0
    assert row["one_ounce"]["financing_usd"] > 0
