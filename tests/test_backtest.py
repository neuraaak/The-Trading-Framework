# ///////////////////////////////////////////////////////////////
# TEST_BACKTEST
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Hand-computable case of the first trial protocol, run through the ports."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from datetime import date
from decimal import Decimal as D

# Third-party
import pytest
from fakes import FlatBroker, InMemoryBarSource, daily_bars

# Local
from trading_framework.application.backtest import replay, run_backtest
from trading_framework.domain.risk import RiskManager
from trading_framework.domain.strategies import BuyAndHold, MovingAverage

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

MA20 = MovingAverage(20)


# ///////////////////////////////////////////////////////////////
# HELPERS
# ///////////////////////////////////////////////////////////////


def control_bars():
    # 19 closes at 100 then one at 120: the mean is 101, the target turns to one ounce.
    return daily_bars([100] * 19 + [120, 110, 110])


def run(capital):
    return replay(
        control_bars(), 20, MA20, FlatBroker(), capital=capital, context=MA20.context
    )


# ///////////////////////////////////////////////////////////////
# TESTS
# ///////////////////////////////////////////////////////////////


def test_buy_covered_by_cash():
    first = run(D(150))["journal"][0]
    assert first["moving_average_20"] == 101
    assert first["order"] == {"action": "buy", "price": D(110), "unit_cost": D(0)}
    assert (first["position"], first["cash"]) == (1, 40)


def test_buy_refused_without_enough_cash():
    result = run(D(105))
    first = result["journal"][0]
    assert first["order"] == {
        "action": "refusal",
        "reason": "insufficient cash",
        "price": D(110),
    }
    assert (first["position"], first["cash"]) == (0, 105)
    assert result["final_cash"] == 105


def test_strategy_only_sees_closed_sessions():
    bars, seen = control_bars(), []

    def spy(history):
        seen.append(history[-1].day)
        return 0

    replay(bars, 20, spy, FlatBroker())
    assert seen == [bars[19].day, bars[20].day]


def test_veto_logged_before_reaching_the_broker():
    result = replay(
        daily_bars([100] * 21),
        20,
        BuyAndHold(2),
        FlatBroker(),
        risk=RiskManager(max_position=1),
    )
    assert result["journal"][0]["order"]["reason"] == "maximum position exceeded"


def test_run_backtest_reads_the_source():
    source = InMemoryBarSource(control_bars())
    result = run_backtest(
        source,
        date(2024, 1, 1),
        date(2024, 1, 21),
        date(2024, 1, 22),
        MA20,
        FlatBroker(),
        capital=D(150),
    )
    assert [line["date"] for line in result["journal"]] == [
        date(2024, 1, 21),
        date(2024, 1, 22),
    ]


def test_run_backtest_rejects_an_unquoted_evaluation_date():
    source = InMemoryBarSource(control_bars())
    with pytest.raises(ValueError, match="not a quoted session"):
        run_backtest(
            source,
            date(2024, 1, 1),
            date(2024, 2, 1),
            date(2024, 2, 2),
            MA20,
            FlatBroker(),
        )
