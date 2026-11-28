# ///////////////////////////////////////////////////////////////
# TEST_GRADIENT_BOOSTING
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""LightGBM adapter: learns a separable rule and repeats its fit."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Third-party
import pytest

pytest.importorskip("lightgbm", reason="the [ml] extra is not installed")

# Local
from trading_framework.infrastructure.models.gradient_boosting import (  # noqa: E402
    LightGbmClassifier,
)

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

ROWS = [[(i % 20) - 9.5, (i * 7 % 13) / 13] for i in range(400)]
LABELS = [int(row[0] > 0) for row in ROWS]


# ///////////////////////////////////////////////////////////////
# TESTS
# ///////////////////////////////////////////////////////////////


def test_learns_a_separable_rule():
    predict = LightGbmClassifier(seed=1).fit(ROWS, LABELS)
    assert predict([5, 0.5]) > 0.5 > predict([-5, 0.5])


def test_same_seed_same_predictions():
    first = LightGbmClassifier(seed=1).fit(ROWS, LABELS)
    second = LightGbmClassifier(seed=1).fit(ROWS, LABELS)
    assert [first(row) for row in ROWS[:50]] == [second(row) for row in ROWS[:50]]
