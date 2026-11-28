# ///////////////////////////////////////////////////////////////
# EXPERIMENTS/ROBUSTNESS
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Robustness of mean reversion at the measured spread: P1, L1, D1 and M1."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import argparse
import json
import random
from bisect import bisect_left
from decimal import Decimal
from itertools import groupby
from pathlib import Path
from statistics import quantiles

# Experiments of this folder
from mean_reversion import GRID, WARMUP, described
from measured_spread import MEASURED_TO
from tick_replay import TICKS_FROM
from walk_forward import FOLDS, SCENARIOS

# Local
from trading_framework.application.backtest import replay
from trading_framework.application.walk_forward import grid_selector, walk_forward
from trading_framework.domain.metrics import exposure
from trading_framework.domain.strategies import BuyAndHold
from trading_framework.infrastructure.data.ev import EvExport
from trading_framework.infrastructure.data.jforex import JForexTicks, lock_of
from trading_framework.infrastructure.data.spliced import SplicedSource
from trading_framework.infrastructure.execution.simulated import SimulatedBroker

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

DRAWS = 1000
P1_MIN_POSITIVE = 5
L1_MIN_POINTS = D1_MIN_POINTS = Decimal("0.5")
M1_MAX_P = Decimal("0.05")


# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////


class Delayed:
    """A strategy deciding one session later: it ignores the last close."""

    def __init__(self, strategy):
        self.strategy = strategy

    def __call__(self, history):
        return self.strategy(history[:-1])


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def mean(values):
    return sum(values, Decimal(0)) / len(values)


def gaps(source, select, broker):
    """Each fold's result, and its gap to buy-and-hold at the same exposure."""
    tested = walk_forward(source, FOLDS, select, broker)
    measured = []
    for fold, result in zip(FOLDS, tested, strict=True):
        q = exposure(result["journal"])["mean_exposure"]
        [equal] = walk_forward(source, [fold], lambda _, q=q: BuyAndHold(q), broker)
        measured.append(result["return_pct"] - equal["return_pct"])
    return tested, measured


def holdings(journal):
    """Lengths of the runs of sessions entered with a position, in order."""
    held = [line["target"] > 0 for line in journal]
    return [len(list(run)) for is_held, run in groupby(held) if is_held]


def placement(rng, sessions, lengths):
    """Random starts of the runs, in shuffled order, with a session between two."""
    lengths = rng.sample(lengths, len(lengths))
    free = sessions - sum(lengths) - (len(lengths) - 1)
    # Stars and bars: slot j leaves `slot - j` free sessions before run j, which
    # also follows j runs and j mandatory gaps, hence a start at slot + offset.
    slots = sorted(rng.sample(range(free + len(lengths)), len(lengths)))
    runs, offset = [], 0
    for slot, length in zip(slots, lengths, strict=True):
        runs.append(range(slot + offset, slot + offset + length))
        offset += length
    return runs


def random_timing(source, tested, broker, rng):
    """Mean return of DRAWS random placements of each fold's runs."""
    folds = []
    for fold, result in zip(FOLDS, tested, strict=True):
        bars = source.bars(fold.train_start, fold.test_end)
        start = bisect_left([bar.day for bar in bars], fold.test_start)
        folds.append((bars, start, holdings(result["journal"])))
    means = []
    for _ in range(DRAWS):
        returns = []
        for bars, start, lengths in folds:
            runs = placement(rng, len(bars) - start, lengths)
            held = {start + i for run in runs for i in run}
            schedule = lambda history, held=held: int(len(history) in held)  # noqa: E731
            returns.append(replay(bars, start, schedule, broker)["return_pct"])
        means.append(mean(returns))
    return means


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="local data folder (.tmp/dukascopy)")
    parser.add_argument("store", type=Path, help="tick store (<data home>/XAUUSD)")
    parser.add_argument("seed", type=int)
    args = parser.parse_args()
    ticks = JForexTicks(args.store, lock_of(args.store))
    source = SplicedSource(EvExport(args.folder), ticks, TICKS_FROM)
    broker = SimulatedBroker(SCENARIOS["main"], ticks.spreads(TICKS_FROM, MEASURED_TO))

    tested, selected_gaps = gaps(source, grid_selector(GRID, broker, WARMUP), broker)
    fixed = [
        {
            **described(c),
            "mean_gap_points": mean(gaps(source, lambda _, c=c: c, broker)[1]),
        }
        for c in GRID
    ]
    positive = sum(c["mean_gap_points"] > 0 for c in fixed)
    best = max(range(len(FOLDS)), key=lambda i: selected_gaps[i])
    others = mean([g for i, g in enumerate(selected_gaps) if i != best])
    # One more warm-up session: a delayed candidate drops the last close.
    delayed = grid_selector([Delayed(c) for c in GRID], broker, WARMUP + 1)
    delayed_gap = mean(gaps(source, delayed, broker)[1])
    strategy_mean = mean([r["return_pct"] for r in tested])
    # A seeded simulation, not a secret: the standard generator is the right one.
    rng = random.Random(args.seed)  # noqa: S311
    means = random_timing(source, tested, broker, rng)
    p_value = Decimal(sum(m >= strategy_mean for m in means)) / DRAWS

    criteria = {
        "P1_grid_stability": {
            "candidates": fixed,
            "positive": positive,
            "met": positive >= P1_MIN_POSITIVE,
        },
        "L1_without_best_fold": {
            "fold_gaps_points": dict(
                zip((f.test_start.year for f in FOLDS), selected_gaps, strict=True)
            ),
            "best_year": FOLDS[best].test_start.year,
            "mean_gap_points": others,
            "met": others >= L1_MIN_POINTS,
        },
        "D1_one_session_delay": {
            "mean_gap_points": delayed_gap,
            "met": delayed_gap >= D1_MIN_POINTS,
        },
        "M1_random_timing": {
            "draws": DRAWS,
            "strategy_mean_return_pct": strategy_mean,
            "random_p95_mean_return_pct": quantiles(means, n=20)[-1],
            "p_value": p_value,
            "met": p_value <= M1_MAX_P,
        },
    }
    report = {
        "seed": args.seed,
        "criteria": criteria,
        "verdict": "pass" if all(c["met"] for c in criteria.values()) else "fail",
    }
    print(json.dumps(report, default=str, indent=2))


# ///////////////////////////////////////////////////////////////
# MAIN ENTRY POINT
# ///////////////////////////////////////////////////////////////

if __name__ == "__main__":
    main()
