# ///////////////////////////////////////////////////////////////
# TEST_CAMPAIGN
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Walk-forward campaign: folds against references, criteria and verdict."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from datetime import date
from decimal import Decimal as D

# Third-party
from fakes import FlatBroker, InMemoryBarSource, daily_bars

# Local
from trading_framework.application.campaign import (
    campaign,
    checks,
    criteria,
    thresholds,
    verdict,
)
from trading_framework.application.walk_forward import Fold
from trading_framework.domain.strategies import MovingAverage

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

MA3 = MovingAverage(3)
SOURCE = InMemoryBarSource(daily_bars([100 + (i * 7) % 11 for i in range(90)]))
FOLDS = [
    Fold(date(2024, 1, 1), date(2024, 2, 1), date(2024, 2, 29)),
    Fold(date(2024, 2, 1), date(2024, 3, 1), date(2024, 3, 30)),
]


# ///////////////////////////////////////////////////////////////
# HELPERS
# ///////////////////////////////////////////////////////////////


def row(ret, gap, drawdown=1, ounce_drawdown=2, trips=2, training=None):
    """A fold reduced to what the criteria read."""
    fold = {
        "strategy": {
            "return_pct": D(ret),
            "max_drawdown_pct": D(drawdown),
            "round_trips": trips,
        },
        "one_ounce": {"max_drawdown_pct": D(ounce_drawdown)},
        "gap_points": D(gap),
    }
    if training is not None:
        fold["training_gap_points"] = D(training)
    return fold


# ///////////////////////////////////////////////////////////////
# TESTS
# ///////////////////////////////////////////////////////////////


def test_rows_compare_the_strategy_with_equal_exposure():
    rows = campaign(SOURCE, FOLDS, lambda _: MA3, FlatBroker(D("0.5")))
    assert [r["year"] for r in rows] == [2024, 2024]
    for r in rows:
        equal = r["equal_exposure"]["return_pct"]
        assert r["gap_points"] == r["strategy"]["return_pct"] - equal
        assert r["one_ounce"]["mean_exposure"] == 1
        assert r["selected"] is MA3
        assert "training_gap_points" not in r


def test_trainer_adds_the_in_sample_gap():
    rows = campaign(SOURCE, FOLDS, lambda _: MA3, FlatBroker(), FlatBroker(), warmup=3)
    assert all("training_gap_points" in r for r in rows)


def test_criteria_of_six_folds():
    rows = [row(2, 1.5, training=3)] * 4 + [row(-1, -0.5, training=3)] * 2
    measured = criteria(rows)
    assert measured["S1_mean_return_pct"] == 1
    assert measured["S2_folds_ahead"] == 4
    assert measured["S3_mean_gap_points"] == D("0.8333333333333333333333333333")
    assert measured["S4_drawdown_within_one_ounce"]
    assert measured["S5_worst_return_pct"] == -1
    assert measured["S7_round_trips"] == 12
    assert measured["S8_test_over_training"] == measured["S3_mean_gap_points"] / 3


def test_verdict_and_its_checks():
    good = criteria([row(2, 1.5, training=2)] * 6)
    assert verdict(good, good, 6) == "pass"
    weak = criteria([row(2, 1.5, training=4)] * 6)  # 1.5 / 4 below 0.5
    assert checks(weak, weak, 6)["S8"] is False
    assert verdict(weak, weak, 6) == "fail"
    rare = criteria([row(2, 1.5, trips=1)] * 6)
    assert verdict(rare, rare, 6) == "inconclusive"


def test_strategy_without_fitting_has_no_s8():
    fixed = criteria([row(2, 1.5)] * 6)
    assert checks(fixed, fixed, 6)["S8"] is None
    assert verdict(fixed, fixed, 6) == "pass"


def test_thresholds_scale_with_the_folds():
    assert thresholds(6)["S2"] == ">= 4 folds"
    assert thresholds(5)["S2"] == ">= 4 folds"
    assert thresholds(5)["S7"] == ">= 10"
