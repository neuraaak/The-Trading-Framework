from decimal import Decimal as D

import pytest
from fakes import daily_bars

from trading_framework.domain.strategies import BuyAndHold, MovingAverage


def test_moving_average_buys_above_the_mean():
    assert MovingAverage(3)(daily_bars([1, 1, 4])) == 1


def test_moving_average_stays_in_cash_when_equal():
    assert MovingAverage(3)(daily_bars([2, 2, 2])) == 0


def test_moving_average_requires_a_full_window():
    with pytest.raises(ValueError, match="3 previous closes"):
        MovingAverage(3)(daily_bars([1, 2]))


def test_buy_and_hold_ignores_prices():
    assert BuyAndHold(D("0.66"))(daily_bars([1])) == D("0.66")
