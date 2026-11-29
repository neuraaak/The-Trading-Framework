# ///////////////////////////////////////////////////////////////
# TEST_RISK
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from decimal import Decimal as D

# Third-party
import pytest

# Local
from fakes import FlatBroker, daily_bars

from trading_framework.application.backtest import replay
from trading_framework.domain.metrics import performance, trade_results
from trading_framework.domain.risk import RiskManager

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

RISK = RiskManager()


# ///////////////////////////////////////////////////////////////
# TESTS
# ///////////////////////////////////////////////////////////////


@pytest.mark.parametrize(
    ("position", "quantity", "cash", "reason"),
    [
        (0, 1, D(110), None),
        (1, -1, D(0), None),
        (0, 1, D("109.99"), "insufficient cash"),
        (1, 1, D(1000), "maximum position exceeded"),
        (0, -1, D(1000), "short sale"),
        (0, D("0.66"), D(1000), None),
    ],
)
def test_veto(position, quantity, cash, reason):
    assert RISK.veto(position, quantity, D(110), cash) == reason


# ///////////////////////////////////////////////////////////////
# FORCED EXITS
# ///////////////////////////////////////////////////////////////


def scripted(*targets):
    """The target of each session, from the first one replayed."""
    return lambda history: targets[len(history) - 1]


def run(prices, strategy, capital=D(1000), **limits):
    bars = daily_bars(prices)
    return replay(bars, 1, strategy, FlatBroker(), capital, RiskManager(**limits))


def actions(result):
    return [(line["order"]["action"], line.get("risk")) for line in result["journal"]]


def test_without_limits_the_journal_carries_no_risk_key():
    result = run([100, 100, 94, 93], scripted(1, 1, 1))
    assert all("risk" not in line for line in result["journal"])


def test_stop_loss_exits_at_the_next_open_then_waits_for_a_reset():
    # Bought at 100; the close of 94 is at least 5 % below: sold at the open of 93.
    # The strategy still wants one ounce: blocked until it targets 0, then free.
    prices = [100, 100, 94, 93, 95, 96, 97]
    result = run(prices, scripted(1, 1, 1, 1, 0, 1), stop_loss=D("0.05"))
    assert actions(result) == [
        ("buy", None),
        ("hold", None),
        ("sell", "stop-loss"),
        ("hold", "stop-loss"),
        ("hold", None),
        ("buy", None),
    ]
    assert result["journal"][2]["order"]["price"] == D(93)
    assert result["journal"][2]["target"] == 1  # what the strategy wanted


def test_take_profit_exits_at_the_next_open():
    result = run([100, 100, 110, 111], scripted(1, 1, 1), take_profit=D("0.10"))
    assert actions(result)[2] == ("sell", "take-profit")
    assert result["journal"][2]["order"]["price"] == D(111)


def test_a_close_above_the_stop_keeps_the_position():
    result = run([100, 100, D("95.01"), 96], scripted(1, 1, 1), stop_loss=D("0.05"))
    assert [a for a, _ in actions(result)] == ["buy", "hold", "hold"]


def test_drawdown_limit_halts_until_the_end_of_the_run():
    # 200 USD, one ounce at 100: the close of 80 leaves 180, 10 % below the peak.
    result = run(
        [100, 100, 80, 79, 90, 100], scripted(1, 1, 1, 1, 1), D(200),
        max_drawdown=D("0.10"),
    )  # fmt: skip
    assert actions(result) == [
        ("buy", None),
        ("hold", None),
        ("sell", "drawdown limit"),
        ("hold", "drawdown limit"),
        ("hold", "drawdown limit"),
    ]


def test_manual_kill_switch_opens_nothing():
    result = run([100, 100, 101], scripted(1, 1), halted=True)
    assert actions(result) == [("hold", "kill switch"), ("hold", "kill switch")]


def test_a_forced_exit_counts_as_a_round_trip():
    # Bought at 100, stopped out at the open of 93: one round trip of -7 USD.
    result = run([100, 100, 94, 93, 92], scripted(1, 1, 1, 1), stop_loss=D("0.05"))
    assert performance(result["journal"], D(1000))["round_trips"] == 1
    assert trade_results(result["journal"], D(1000)) == [D(-7)]
