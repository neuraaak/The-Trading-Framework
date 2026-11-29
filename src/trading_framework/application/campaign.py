# ///////////////////////////////////////////////////////////////
# APPLICATION/CAMPAIGN - Walk-forward campaign against the S1 to S8 thresholds
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Walk-forward campaign: folds, references and the S1 to S8 thresholds.

The thresholds are those fixed for the archived campaigns on six yearly folds
(docs/workstreams/walk-forward.md and mean-reversion.md). S2 and S7 scale with
the number of folds: two thirds of the folds ahead, two round trips a fold.
S8 compares yearly gaps: the in-sample gap is divided by the training years.
"""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from collections.abc import Sequence
from decimal import Decimal
from math import ceil
from typing import Any

# Local
from trading_framework.application.backtest import CAPITAL, replay
from trading_framework.application.ports import BarSource, Broker
from trading_framework.application.walk_forward import Fold, Selector, walk_forward
from trading_framework.domain.metrics import (
    exposure,
    financing,
    performance,
    risk_adjusted,
    session_closes,
    trade_statistics,
)
from trading_framework.domain.risk import RiskManager
from trading_framework.domain.strategies import BuyAndHold

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

S3_MIN_GAP = Decimal(1)
S5_WORST_RETURN = Decimal(-10)
S8_MIN_RATIO = Decimal("0.5")


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def summary(result: dict[str, Any], capital: Decimal = CAPITAL) -> dict[str, Any]:
    """Performance and §17 metrics of one yearly fold."""
    journal = result["journal"]
    keys = ("return_pct", "max_drawdown_pct", "round_trips", "costs_usd")
    return {
        **{key: performance(journal, capital)[key] for key in keys},
        **exposure(journal),
        "financing_usd": financing(journal),
        # Each fold is one calendar year: its sessions are the yearly count.
        **risk_adjusted(journal, capital, len(session_closes(journal))),
        **trade_statistics(journal, capital),
    }


def campaign(
    source: BarSource,
    folds: Sequence[Fold],
    select: Selector,
    broker: Broker,
    trainer: Broker | None = None,
    warmup: int = 0,
    capital: Decimal = CAPITAL,
    risk: RiskManager = RiskManager(),
) -> list[dict[str, Any]]:
    """Each fold against buy-and-hold of one ounce and at equal exposure.

    With a `trainer`, the fitted strategy is also replayed on its own training
    sessions from session `warmup`, for S8, at the trainer's costs. The `risk`
    rules apply to the strategy only; the references hold continuously.
    """
    tested = walk_forward(source, folds, select, broker, capital, risk)
    ounce = walk_forward(source, folds, lambda _: BuyAndHold(1), broker, capital)
    rows = []
    for fold, result, one in zip(folds, tested, ounce, strict=True):
        q = exposure(result["journal"])["mean_exposure"]
        [equal] = walk_forward(source, [fold], lambda _, q=q: BuyAndHold(q), broker)
        bars = source.bars(fold.train_start, fold.test_start)
        training = [bar for bar in bars if bar.day < fold.test_start]
        strategy = select(training)
        row = {
            "year": fold.test_start.year,
            "selected": strategy,
            "strategy": summary(result, capital),
            "one_ounce": summary(one, capital),
            "equal_exposure": summary(equal, capital),
            "gap_points": result["return_pct"] - equal["return_pct"],
        }
        if trainer is not None:
            years = max(round((fold.test_start - fold.train_start).days / 365.25), 1)
            fitted = replay(training, warmup, strategy, trainer, capital, risk)
            q = exposure(fitted["journal"])["mean_exposure"]
            same = replay(training, warmup, BuyAndHold(q), trainer, capital)
            gap = fitted["return_pct"] - same["return_pct"]
            row["training_gap_points"] = gap / years
        rows.append(row)
    return rows


def criteria(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """S1 to S5, S7, and S8 when the folds carry a training gap."""
    n = len(rows)
    returns = [row["strategy"]["return_pct"] for row in rows]
    gaps = [row["gap_points"] for row in rows]
    measured = {
        "S1_mean_return_pct": sum(returns) / n,
        "S2_folds_ahead": sum(gap > 0 for gap in gaps),
        "S3_mean_gap_points": sum(gaps) / n,
        "S4_drawdown_within_one_ounce": all(
            row["strategy"]["max_drawdown_pct"] <= row["one_ounce"]["max_drawdown_pct"]
            for row in rows
        ),
        "S5_worst_return_pct": min(returns),
        "S7_round_trips": sum(row["strategy"]["round_trips"] for row in rows),
    }
    if all("training_gap_points" in row for row in rows):
        training = sum(row["training_gap_points"] for row in rows) / n
        measured["S8_mean_training_gap_points"] = training
        measured["S8_test_over_training"] = (
            measured["S3_mean_gap_points"] / training if training > 0 else None
        )
    return measured


def thresholds(folds: int) -> dict[str, str]:
    """The bar of each criterion for `folds` folds."""
    return {
        "S1": "> 0 %",
        "S2": f">= {ceil(2 * folds / 3)} folds",
        "S3": f">= +{S3_MIN_GAP} pt",
        "S4": "every fold",
        "S5": f">= {S5_WORST_RETURN} %",
        "S6": "S1 to S3 at stress costs",
        "S7": f">= {2 * folds}",
        "S8": f">= {S8_MIN_RATIO}",
    }


def checks(
    main: dict[str, Any], stress: dict[str, Any], folds: int
) -> dict[str, bool | None]:
    """Whether each criterion is met; S8 is None for a strategy that fits nothing."""

    def s1_s3(c: dict[str, Any]) -> bool:
        return (
            c["S1_mean_return_pct"] > 0
            and c["S2_folds_ahead"] >= ceil(2 * folds / 3)
            and c["S3_mean_gap_points"] >= S3_MIN_GAP
        )

    s8 = main.get("S8_test_over_training", "absent")
    return {
        "S1": main["S1_mean_return_pct"] > 0,
        "S2": main["S2_folds_ahead"] >= ceil(2 * folds / 3),
        "S3": main["S3_mean_gap_points"] >= S3_MIN_GAP,
        "S4": main["S4_drawdown_within_one_ounce"],
        "S5": main["S5_worst_return_pct"] >= S5_WORST_RETURN,
        "S6": s1_s3(stress),  # S1 to S3 still hold at stress costs
        "S7": main["S7_round_trips"] >= 2 * folds,
        "S8": None if s8 == "absent" else s8 is not None and s8 >= S8_MIN_RATIO,
    }


def verdict(main: dict[str, Any], stress: dict[str, Any], folds: int) -> str:
    """Pass, fail, or inconclusive with too few round trips (S7)."""
    met = checks(main, stress, folds)
    if not met["S7"]:
        return "inconclusive"
    return "pass" if all(v for v in met.values() if v is not None) else "fail"


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["campaign", "checks", "criteria", "summary", "thresholds", "verdict"]
