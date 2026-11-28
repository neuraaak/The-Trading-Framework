"""Walk-forward use case: select on past sessions, then test on the next ones."""

from bisect import bisect_left
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from trading_framework.application.backtest import CAPITAL, Context, replay
from trading_framework.application.ports import BarSource, Broker
from trading_framework.domain.market import Bar
from trading_framework.domain.risk import RiskManager
from trading_framework.domain.strategies import Strategy

__all__ = ["Fold", "Selector", "walk_forward", "yearly_folds"]

# Receives the training sessions only and returns the strategy to test.
type Selector = Callable[[Sequence[Bar]], Strategy]


@dataclass(frozen=True)
class Fold:
    """Training from `train_start`, test from `test_start` to `test_end` included."""

    train_start: date
    test_start: date
    test_end: date


def yearly_folds(
    first_test_year: int, last_test_year: int, train_years: int = 1
) -> list[Fold]:
    """One test fold per calendar year, trained on the `train_years` before it."""
    return [
        Fold(date(year - train_years, 1, 1), date(year, 1, 1), date(year, 12, 31))
        for year in range(first_test_year, last_test_year + 1)
    ]


def walk_forward(
    source: BarSource,
    folds: Sequence[Fold],
    select: Selector,
    broker: Broker,
    capital: Decimal = CAPITAL,
    risk: RiskManager = RiskManager(),
    context: Context | None = None,
) -> list[dict[str, Any]]:
    """Replay each fold on its own capital, from its first session on `test_start`.

    `select` only sees the sessions before the test; the replay keeps them as
    history, so indicators are warm on the first tested session. Each fold ends
    with the replay's final liquidation.
    """
    for fold in folds:
        if not fold.train_start < fold.test_start <= fold.test_end:
            raise ValueError(f"{fold} must train before it tests")
    for previous, fold in zip(folds, folds[1:], strict=False):
        if fold.test_start <= previous.test_end:
            raise ValueError(f"{fold} tests before the end of the previous fold")
    results = []
    for fold in folds:
        bars = source.bars(fold.train_start, fold.test_end)
        start = bisect_left([bar.day for bar in bars], fold.test_start)
        strategy = select(bars[:start])
        result = replay(bars, start, strategy, broker, capital, risk, context)
        results.append({"fold": fold, **result})
    return results
