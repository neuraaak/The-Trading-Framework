# ///////////////////////////////////////////////////////////////
# TEST_FEATURES
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Model variables computed by hand on a linear series of closes."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from datetime import date, timedelta
from decimal import Decimal
from statistics import stdev

# Third-party
import pytest

# Local
from trading_framework.domain.features import HISTORY, NAMES, features
from trading_framework.domain.market import Bar

# ///////////////////////////////////////////////////////////////
# HELPERS
# ///////////////////////////////////////////////////////////////


def linear(n, first=date(2024, 1, 1)):
    """Closes 101, 102, ..., each session opening 0.5 below its close."""
    return [
        Bar(
            first + timedelta(days=i),
            Decimal(101 + i) - Decimal("0.5"),
            Decimal(101 + i),
        )
        for i in range(n)
    ]


# ///////////////////////////////////////////////////////////////
# TESTS
# ///////////////////////////////////////////////////////////////


def test_variables_of_a_linear_series():
    history = linear(60)  # closes up to 160; only the last 50 count
    named = dict(zip(NAMES, features(history), strict=True))
    assert named["return_1"] == pytest.approx(160 / 159 - 1)
    assert named["return_5"] == pytest.approx(156 / 155 - 1)
    assert named["overnight_gap"] == pytest.approx(159.5 / 159 - 1)
    assert named["open_to_close"] == pytest.approx(160 / 159.5 - 1)
    assert named["distance_ma_20"] == pytest.approx(160 / 150.5 - 1)
    assert named["distance_ma_50"] == pytest.approx(160 / 135.5 - 1)
    assert named["zscore_20"] == pytest.approx(9.5 / stdev(range(141, 161)))
    assert named["weekday"] == history[-1].day.weekday()


def test_flat_series_has_a_zero_zscore():
    flat = [
        Bar(date(2024, 1, 1) + timedelta(days=i), Decimal(100), Decimal(100))
        for i in range(HISTORY)
    ]
    named = dict(zip(NAMES, features(flat), strict=True))
    assert named["zscore_20"] == 0
    assert named["volatility_20"] == 0


def test_short_history_rejected():
    with pytest.raises(ValueError, match="50 previous sessions"):
        features(linear(HISTORY - 1))
