# ///////////////////////////////////////////////////////////////
# EXPERIMENTS/HMM_REGIMES
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Calm regime of a Gaussian HMM, 2020 to 2025: walk-forward, then robustness if it passes."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import argparse
import json
import random
from dataclasses import asdict
from datetime import date
from decimal import Decimal
from pathlib import Path
from statistics import quantiles

# Experiments of this folder
from measured_spread import MEASURED_TO, STRESS_FACTOR
from robustness import D1_MIN_POINTS, DRAWS, M1_MAX_P, Delayed, mean, random_timing
from tick_replay import TICKS_FROM
from walk_forward import FOLDS, SCENARIOS

# Local
from trading_framework.application.campaign import campaign, criteria, verdict
from trading_framework.application.walk_forward import Fold, walk_forward
from trading_framework.domain.regimes import calm_regime
from trading_framework.infrastructure.data.ev import EvExport
from trading_framework.infrastructure.data.jforex import JForexTicks, lock_of
from trading_framework.infrastructure.data.spliced import SplicedSource
from trading_framework.infrastructure.execution.simulated import SimulatedBroker

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

# Expanding training: every session since 2019, the same six test folds.
EXPANDING = [Fold(date(2019, 1, 1), f.test_start, f.test_end) for f in FOLDS]
WARMUP = 1  # one previous close is enough for the filter, which needs no window


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def delayed(training):
    """D1: the same fitted model, deciding one session later."""
    return Delayed(calm_regime(training))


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
    main_broker = brokers["main"]

    runs = {
        name: campaign(source, EXPANDING, calm_regime, b, main_broker, WARMUP)
        for name, b in brokers.items()
    }
    measured = {name: criteria(rows) for name, rows in runs.items()}
    reference = json.loads(args.reference.read_text(encoding="utf-8"))
    mr_s3 = Decimal(
        reference["measured"]["mean_reversion"]["criteria"]["main"][
            "S3_mean_gap_points"
        ]
    )
    walk = verdict(measured["main"], measured["stress"], len(EXPANDING))
    beats = measured["main"]["S3_mean_gap_points"] > mr_s3
    stage1 = "pass" if walk == "pass" and beats else "fail"

    stage2 = None
    if stage1 == "pass":
        late = campaign(source, EXPANDING, delayed, main_broker)
        delayed_gap = mean([row["gap_points"] for row in late])
        tested = walk_forward(source, EXPANDING, calm_regime, main_broker)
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
        "scenarios": {
            name: {
                "folds": [
                    {**row, "selected": asdict(row["selected"].model)} for row in rows
                ],
                "criteria": measured[name],
            }
            for name, rows in runs.items()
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
