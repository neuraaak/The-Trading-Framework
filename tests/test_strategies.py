# ///////////////////////////////////////////////////////////////
# TEST_STRATEGIES
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from decimal import Decimal as D

# Third-party
import pytest
from fakes import daily_bars

# Local
from trading_framework.domain.strategies import BuyAndHold, MeanReversion, MovingAverage

# ///////////////////////////////////////////////////////////////
# TESTS
# ///////////////////////////////////////////////////////////////


def test_moving_average_buys_above_the_mean():
    assert MovingAverage(3)(daily_bars([1, 1, 4])) == 1


def test_moving_average_stays_in_cash_when_equal():
    assert MovingAverage(3)(daily_bars([2, 2, 2])) == 0


def test_moving_average_requires_a_full_window():
    with pytest.raises(ValueError, match="3 previous closes"):
        MovingAverage(3)(daily_bars([1, 2]))


def test_buy_and_hold_ignores_prices():
    assert BuyAndHold(D("0.66"))(daily_bars([1])) == D("0.66")


REVERSION = MeanReversion(3, D(1))


def test_mean_reversion_enters_one_deviation_below_the_mean():
    # 10, 12, 8: mean 10, sample deviation 2, so 8 sits exactly on the threshold.
    assert REVERSION(daily_bars([10, 12, 8])) == 1


def test_mean_reversion_holds_until_back_at_the_mean():
    # After 8, the close of 9 is below its mean of 9.67 but above the threshold.
    assert REVERSION(daily_bars([10, 12, 8, 9])) == 1
    # 11 is above the mean of 9.33: exit.
    assert REVERSION(daily_bars([10, 12, 8, 9, 11])) == 0


def test_mean_reversion_without_signal_stays_in_cash():
    # 10, 12, 9: mean 10.33, deviation 1.53: 9 is above the threshold of 8.81.
    assert REVERSION(daily_bars([10, 12, 9])) == 0
    assert REVERSION(daily_bars([5, 5, 5])) == 0


def test_mean_reversion_requires_a_full_window():
    with pytest.raises(ValueError, match="3 previous closes"):
        REVERSION(daily_bars([1, 2]))
