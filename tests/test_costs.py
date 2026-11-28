# ///////////////////////////////////////////////////////////////
# TEST_COSTS
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from datetime import date
from decimal import Decimal as D

# Third-party
import pytest
from fakes import daily_bars

# Local
from trading_framework.application.backtest import replay
from trading_framework.domain.metrics import financing, performance
from trading_framework.domain.orders import Order, Timing
from trading_framework.domain.strategies import BuyAndHold
from trading_framework.infrastructure.execution.simulated import (
    CostModel,
    SimulatedBroker,
)

# ///////////////////////////////////////////////////////////////
# TESTS
# ///////////////////////////////////////////////////////////////


def test_default_matches_the_archived_workstreams():
    assert CostModel().per_execution == D("0.30")


def test_commission_added_to_each_execution():
    assert CostModel(D("0.40"), D("0.10"), D("0.05")).per_execution == D("0.35")


def test_quote_applies_the_adverse_gap():
    broker, bar = SimulatedBroker(), daily_bars([110])[0]
    assert broker.quote(Order(1, Timing.OPEN), bar).price == D("110.30")
    assert broker.quote(Order(-1, Timing.CLOSE), bar).price == D("109.70")


def test_quote_applies_the_measured_spread_of_the_session():
    bar, other = daily_bars([110, 120])
    broker = SimulatedBroker(spreads={bar.day: (D("0.20"), D("1.00"))})
    assert broker.quote(Order(1, Timing.OPEN), bar).price == D("110.20")
    assert broker.quote(Order(-1, Timing.CLOSE), bar).price == D("109.40")
    # Without a measured spread, the cost model's spread applies.
    assert broker.quote(Order(1, Timing.OPEN), other).price == D("120.30")


def test_carry_proportional_to_nights():
    broker = SimulatedBroker(CostModel(annual_financing=D("0.365")))
    friday = daily_bars([110], first=date(2024, 1, 5))[0]
    assert broker.carry(1, friday, date(2024, 1, 8)) == D("0.33")


def test_negative_cost_rejected():
    with pytest.raises(ValueError, match="negative"):
        CostModel(slippage=D("-0.01"))


def test_carry_charged_each_night_except_after_liquidation():
    # Four sessions at 110, start at the second: two nights carried at 0.11 USD.
    costs = CostModel(D(0), D(0), annual_financing=D("0.365"))
    result = replay(
        daily_bars([110] * 4), 1, BuyAndHold(1), SimulatedBroker(costs), capital=D(150)
    )
    journal = result["journal"]
    assert [line.get("financing") for line in journal] == [D("0.11"), D("0.11"), None]
    assert financing(journal) == D("0.22")
    assert result["final_cash"] == D("149.78")
    assert performance(journal, D(150))["costs_usd"] == 0
