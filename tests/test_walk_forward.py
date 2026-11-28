"""Walk-forward folds: no overlap, no look-ahead, one fold equals one backtest."""

from datetime import date
from decimal import Decimal as D

import pytest
from fakes import FlatBroker, InMemoryBarSource, daily_bars

from trading_framework.application.backtest import run_backtest
from trading_framework.application.walk_forward import Fold, walk_forward, yearly_folds
from trading_framework.domain.strategies import BuyAndHold, MovingAverage

MA3 = MovingAverage(3)
# 1 January 2024 to 30 March 2024: 90 calendar days, every one quoted.
SOURCE = InMemoryBarSource(daily_bars([100 + (i * 7) % 11 for i in range(90)]))
FOLDS = [
    Fold(date(2024, 1, 1), date(2024, 2, 1), date(2024, 2, 29)),
    Fold(date(2024, 2, 1), date(2024, 3, 1), date(2024, 3, 30)),
]


def test_single_fold_equals_run_backtest():
    fold = FOLDS[0]
    folded = walk_forward(SOURCE, [fold], lambda _: MA3, FlatBroker(D("0.5")))
    direct = run_backtest(
        SOURCE,
        fold.train_start,
        fold.test_start,
        fold.test_end,
        MA3,
        FlatBroker(D("0.5")),
    )
    assert folded == [{"fold": fold, **direct}]


def test_selection_only_sees_training_sessions():
    seen = []

    def select(training):
        seen.append((training[0].day, training[-1].day))
        return MA3

    walk_forward(SOURCE, FOLDS, select, FlatBroker())
    assert seen == [
        (date(2024, 1, 1), date(2024, 1, 31)),
        (date(2024, 2, 1), date(2024, 2, 29)),
    ]


def test_strategy_never_sees_the_session_it_trades():
    seen = []

    def strategy(history):
        seen.append(history[-1].day)
        return 0

    results = walk_forward(SOURCE, FOLDS, lambda _: strategy, FlatBroker())
    lines = [line for result in results for line in result["journal"]]
    assert all(eve < line["date"] for eve, line in zip(seen, lines, strict=True))
    for result, fold in zip(results, FOLDS, strict=True):
        days = [line["date"] for line in result["journal"]]
        assert (days[0], days[-1]) == (fold.test_start, fold.test_end)


def test_each_fold_restarts_from_capital_and_liquidates():
    results = walk_forward(SOURCE, FOLDS, lambda _: BuyAndHold(1), FlatBroker())
    for result in results:
        first = result["journal"][0]
        assert first["cash_after_open"] == 5000 - first["open"]
        assert result["journal"][-1]["position"] == 0


def test_test_windows_cannot_overlap():
    overlapping = [
        FOLDS[0],
        Fold(date(2024, 2, 1), date(2024, 2, 29), date(2024, 3, 30)),
    ]
    with pytest.raises(ValueError, match="before the end of the previous fold"):
        walk_forward(SOURCE, overlapping, lambda _: MA3, FlatBroker())


def test_training_must_precede_the_test():
    with pytest.raises(ValueError, match="must train before it tests"):
        walk_forward(
            SOURCE,
            [Fold(date(2024, 2, 1), date(2024, 2, 1), date(2024, 2, 29))],
            lambda _: MA3,
            FlatBroker(),
        )


def test_yearly_folds_roll_one_year_forward():
    assert yearly_folds(2020, 2021, train_years=2) == [
        Fold(date(2018, 1, 1), date(2020, 1, 1), date(2020, 12, 31)),
        Fold(date(2019, 1, 1), date(2021, 1, 1), date(2021, 12, 31)),
    ]
