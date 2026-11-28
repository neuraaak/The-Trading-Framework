# ///////////////////////////////////////////////////////////////
# EXPERIMENTS/MEAN_REVERSION
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Walk-forward of mean reversion fitted on a grid, 2020 to 2025, against S1 to S8."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import argparse
import json
from decimal import Decimal
from pathlib import Path

# Experiments of this folder
from walk_forward import FOLDS, SCENARIOS, SWITCH, criteria, summary

# Local
from trading_framework.application.backtest import replay
from trading_framework.application.walk_forward import grid_selector, walk_forward
from trading_framework.domain.metrics import exposure
from trading_framework.domain.strategies import BuyAndHold, MeanReversion
from trading_framework.infrastructure.data.ev import EvExport
from trading_framework.infrastructure.data.spliced import SplicedSource
from trading_framework.infrastructure.data.touhid import TouhidExport
from trading_framework.infrastructure.execution.simulated import SimulatedBroker

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

GRID = [
    MeanReversion(window, Decimal(entry))
    for window in (10, 20, 50)
    for entry in ("1.0", "1.5", "2.0")
]
WARMUP = 50  # the 51st training session is the first evaluated
MAIN = SimulatedBroker(SCENARIOS["main"])  # training always evaluates at main costs
SELECT = grid_selector(GRID, MAIN, WARMUP)


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def described(strategy):
    if isinstance(strategy, MeanReversion):
        return {"window": strategy.window, "entry": strategy.entry}
    return None  # no eligible candidate: the fold stays flat


def training_gap(training, strategy, trainer):
    """Gap to buy-and-hold at the strategy's own training exposure."""
    fitted = replay(training, WARMUP, strategy, trainer)
    q = exposure(fitted["journal"])["mean_exposure"]
    equal = replay(training, WARMUP, BuyAndHold(q), trainer)
    return fitted["return_pct"] - equal["return_pct"]


def scenario(source, broker, trainer=MAIN):
    select = grid_selector(GRID, trainer, WARMUP)
    tested = walk_forward(source, FOLDS, select, broker)
    ounce = walk_forward(source, FOLDS, lambda _: BuyAndHold(1), broker)
    folds = []
    for fold, result, one in zip(FOLDS, tested, ounce, strict=True):
        training = source.bars(fold.train_start, fold.test_start)
        training = [bar for bar in training if bar.day < fold.test_start]
        selected = select(training)
        q = exposure(result["journal"])["mean_exposure"]
        [equal] = walk_forward(source, [fold], lambda _, q=q: BuyAndHold(q), broker)
        folds.append(
            {
                "year": fold.test_start.year,
                "selected": described(selected),
                "training_gap_points": training_gap(training, selected, trainer),
                "strategy": summary(result),
                "one_ounce": summary(one),
                "equal_exposure": summary(equal),
                "gap_equal_points": result["return_pct"] - equal["return_pct"],
            }
        )
    return folds


def with_s8(folds):
    measured = criteria(folds)
    n = len(folds)
    training = sum(f["training_gap_points"] for f in folds) / n
    measured["S8_mean_training_gap_points"] = training
    measured["S8_test_over_training"] = (
        measured["S3_mean_gap_points"] / training if training > 0 else None
    )
    return measured


def verdict(main, stress):
    def s1_s3(c):
        return (
            c["S1_mean_return_pct"] > 0
            and c["S2_folds_ahead"] >= 4
            and c["S3_mean_gap_points"] >= 1
        )

    if main["S7_round_trips"] < 12:
        return "inconclusive"
    s8 = main["S8_test_over_training"]
    passed = (
        s1_s3(main)
        and main["S4_drawdown_within_one_ounce"]
        and main["S5_worst_return_pct"] >= -10
        and s1_s3(stress)
        and s8 is not None
        and s8 >= Decimal("0.5")
    )
    return "pass" if passed else "fail"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="local data folder (.tmp/dukascopy)")
    folder = parser.parse_args().folder
    source = SplicedSource(EvExport(folder), TouhidExport(folder), SWITCH)
    scenarios = {
        name: scenario(source, SimulatedBroker(costs))
        for name, costs in SCENARIOS.items()
    }
    measured = {name: with_s8(folds) for name, folds in scenarios.items()}
    report = {
        "grid": [described(candidate) for candidate in GRID],
        "warmup_sessions": WARMUP,
        "scenarios": {
            name: {
                "costs": vars(SCENARIOS[name]),
                "folds": scenarios[name],
                "criteria": measured[name],
            }
            for name in SCENARIOS
        },
        "verdict": verdict(measured["main"], measured["stress"]),
    }
    print(json.dumps(report, default=str, indent=2))


# ///////////////////////////////////////////////////////////////
# MAIN ENTRY POINT
# ///////////////////////////////////////////////////////////////

if __name__ == "__main__":
    main()
