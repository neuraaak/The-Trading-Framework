# ///////////////////////////////////////////////////////////////
# EXPERIMENTS/LIGHTGBM_DIRECTION
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""LightGBM direction model, 2020 to 2025: walk-forward, then robustness if it passes."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import argparse
import json
import random
from datetime import date
from decimal import Decimal
from pathlib import Path
from statistics import quantiles

# Experiments of this folder
from mean_reversion import verdict, with_s8
from measured_spread import MEASURED_TO, STRESS_FACTOR
from robustness import D1_MIN_POINTS, DRAWS, M1_MAX_P, Delayed, mean, random_timing
from tick_replay import TICKS_FROM
from walk_forward import FOLDS, SCENARIOS, summary

# Local
from trading_framework.application.backtest import replay
from trading_framework.application.models import Predicted, model_selector
from trading_framework.application.walk_forward import Fold, walk_forward
from trading_framework.domain.features import HISTORY, features
from trading_framework.domain.metrics import exposure
from trading_framework.domain.strategies import BuyAndHold
from trading_framework.infrastructure.data.ev import EvExport
from trading_framework.infrastructure.data.jforex import JForexTicks, lock_of
from trading_framework.infrastructure.data.spliced import SplicedSource
from trading_framework.infrastructure.execution.simulated import SimulatedBroker
from trading_framework.infrastructure.models.gradient_boosting import (
    LightGbmClassifier,
)

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

# Expanding training: every session since 2019, the same six test folds.
EXPANDING = [Fold(date(2019, 1, 1), f.test_start, f.test_end) for f in FOLDS]


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def training_gap(training, strategy, broker):
    """In-sample gap: the fitted model over its own training sessions."""
    fitted = replay(training, HISTORY, strategy, broker)
    q = exposure(fitted["journal"])["mean_exposure"]
    equal = replay(training, HISTORY, BuyAndHold(q), broker)
    return fitted["return_pct"] - equal["return_pct"]


def scenario(source, broker, select):
    tested = walk_forward(source, EXPANDING, select, broker)
    ounce = walk_forward(source, EXPANDING, lambda _: BuyAndHold(1), broker)
    folds = []
    for fold, result, one in zip(EXPANDING, tested, ounce, strict=True):
        training = [
            b
            for b in source.bars(fold.train_start, fold.test_start)
            if b.day < fold.test_start
        ]
        q = exposure(result["journal"])["mean_exposure"]
        [equal] = walk_forward(source, [fold], lambda _, q=q: BuyAndHold(q), broker)
        folds.append(
            {
                "year": fold.test_start.year,
                "training_sessions": len(training),
                "training_gap_points": training_gap(training, select(training), broker),
                "strategy": summary(result),
                "one_ounce": summary(one),
                "equal_exposure": summary(equal),
                "gap_equal_points": result["return_pct"] - equal["return_pct"],
            }
        )
    return folds, tested


def delayed_selector(classifier):
    """D1: the model fitted and traded on variables one session late.

    The row of session i reads `bars[:i - 1]`, with the label of session i.
    """

    def delayed(training):
        rows = [
            features(training[: i - 1]) for i in range(HISTORY + 1, len(training) - 1)
        ]
        labels = [
            int(training[i + 1].open > training[i].open)
            for i in range(HISTORY + 1, len(training) - 1)
        ]
        return Delayed(Predicted(classifier.fit(rows, labels)))

    return delayed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="local data folder (.tmp/dukascopy)")
    parser.add_argument("store", type=Path, help="tick store (<data home>/XAUUSD)")
    parser.add_argument("reference", type=Path, help="measured-spread.json")
    parser.add_argument("seed", type=int)
    args = parser.parse_args()
    ticks = JForexTicks(args.store, lock_of(args.store))
    source = SplicedSource(EvExport(args.folder), ticks, TICKS_FROM)
    spreads = ticks.spreads(TICKS_FROM, MEASURED_TO)
    stressed = {
        d: (o * STRESS_FACTOR, c * STRESS_FACTOR) for d, (o, c) in spreads.items()
    }
    brokers = {
        "main": SimulatedBroker(SCENARIOS["main"], spreads),
        "stress": SimulatedBroker(SCENARIOS["stress"], stressed),
    }
    classifier = LightGbmClassifier(seed=args.seed)
    select = model_selector(classifier)

    runs = {name: scenario(source, b, select) for name, b in brokers.items()}
    measured = {name: with_s8(folds) for name, (folds, _) in runs.items()}
    reference = json.loads(args.reference.read_text(encoding="utf-8"))
    mr_s3 = Decimal(
        reference["measured"]["mean_reversion"]["criteria"]["main"][
            "S3_mean_gap_points"
        ]
    )
    walk = verdict(measured["main"], measured["stress"])
    beats = measured["main"]["S3_mean_gap_points"] > mr_s3
    stage1 = "pass" if walk == "pass" and beats else "fail"

    stage2 = None
    if stage1 == "pass":
        main_broker = brokers["main"]
        _, delayed_tested = scenario(source, main_broker, delayed_selector(classifier))
        delayed_gaps = []
        for fold, result in zip(EXPANDING, delayed_tested, strict=True):
            q = exposure(result["journal"])["mean_exposure"]
            [eq] = walk_forward(
                source, [fold], lambda _, q=q: BuyAndHold(q), main_broker
            )
            delayed_gaps.append(result["return_pct"] - eq["return_pct"])
        delayed_gap = mean(delayed_gaps)
        tested = runs["main"][1]
        strategy_mean = mean([r["return_pct"] for r in tested])
        # A seeded simulation, not a secret: the standard generator is the right one.
        rng = random.Random(args.seed)  # noqa: S311
        means = random_timing(source, tested, main_broker, rng)
        p_value = Decimal(sum(m >= strategy_mean for m in means)) / DRAWS
        stage2 = {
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

    passed = stage1 == "pass" and all(c["met"] for c in stage2.values())
    report = {
        "seed": args.seed,
        "model": vars(classifier),
        "scenarios": {
            name: {"folds": folds, "criteria": measured[name]}
            for name, (folds, _) in runs.items()
        },
        "stage1": {
            "walk_forward_verdict": walk,
            "mean_reversion_S3_points": mr_s3,
            "beats_mean_reversion": beats,
            "verdict": stage1,
        },
        "stage2": stage2,
        "verdict": "pass" if passed else "fail",
    }
    print(json.dumps(report, default=str, indent=2))


# ///////////////////////////////////////////////////////////////
# MAIN ENTRY POINT
# ///////////////////////////////////////////////////////////////

if __name__ == "__main__":
    main()
