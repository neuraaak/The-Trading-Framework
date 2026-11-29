# ///////////////////////////////////////////////////////////////
# APPLICATION/WALK_FORWARD
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Walk-forward use case: select on past sessions, then test on the next ones."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from bisect import bisect_left
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

# Local
from trading_framework.application.backtest import CAPITAL, Context, replay
from trading_framework.application.ports import BarSource, Broker
from trading_framework.domain.market import Bar
from trading_framework.domain.metrics import (
    risk_adjusted,
    session_closes,
    trade_statistics,
)
from trading_framework.domain.risk import RiskManager
from trading_framework.domain.strategies import BuyAndHold, Strategy

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

# Receives the training sessions only and returns the strategy to test.
type Selector = Callable[[Sequence[Bar]], Strategy]


# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////


@dataclass(frozen=True)
class Fold:
    """Training from `train_start`, test from `test_start` to `test_end` included."""

    train_start: date
    test_start: date
    test_end: date


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def yearly_folds(
    first_test_year: int, last_test_year: int, train_years: int = 1
) -> list[Fold]:
    """One test fold per calendar year, trained on the `train_years` before it."""
    return [
        Fold(date(year - train_years, 1, 1), date(year, 1, 1), date(year, 12, 31))
        for year in range(first_test_year, last_test_year + 1)
    ]


def grid_selector(
    candidates: Sequence[Strategy],
    broker: Broker,
    warmup: int,
    min_trades: int = 3,
    capital: Decimal = CAPITAL,
    risk: RiskManager = RiskManager(),
) -> Selector:
    """Pick the candidate with the best training Sharpe, from session `warmup` on.

    Candidates with fewer than `min_trades` trades or no Sharpe are left out; a
    tie keeps the first. Without any eligible candidate, the fold stays flat. The
    training replays apply the `risk` rules, as the test does.
    """

    def select(training: Sequence[Bar]) -> Strategy:
        best, best_sharpe = BuyAndHold(0), None
        for candidate in candidates:
            result = replay(training, warmup, candidate, broker, capital, risk)
            journal = result["journal"]
            if trade_statistics(journal, capital)["trades"] < min_trades:
                continue
            sharpe = risk_adjusted(journal, capital, len(session_closes(journal)))[
                "sharpe"
            ]
            if sharpe is not None and (best_sharpe is None or sharpe > best_sharpe):
                best, best_sharpe = candidate, sharpe
        return best

    return select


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


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["Fold", "Selector", "grid_selector", "walk_forward", "yearly_folds"]
