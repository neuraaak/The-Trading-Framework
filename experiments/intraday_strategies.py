# ///////////////////////////////////////////////////////////////
# EXPERIMENTS/INTRADAY_STRATEGIES
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Moving average and mean reversion on four-hour bars, flat overnight, 2021-2025."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import argparse
import json
from decimal import Decimal
from pathlib import Path

# Local
from trading_framework.application.campaign import campaign, checks, criteria, verdict
from trading_framework.application.walk_forward import (
    grid_selector,
    walk_forward,
    yearly_folds,
)
from trading_framework.domain.metrics import performance
from trading_framework.domain.risk import RiskManager
from trading_framework.domain.strategies import BuyAndHold, MeanReversion, MovingAverage
from trading_framework.infrastructure.data.jforex import (
    FourHourBars,
    JForexTicks,
    lock_of,
)
from trading_framework.infrastructure.execution.simulated import (
    CostModel,
    SimulatedBroker,
)

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

FOLDS = yearly_folds(2021, 2025)
CARRY = Decimal("0.0692")
STRESS = Decimal("1.5")
WARMUP = 120  # the longest window, so every candidate is warm from the 121st bar
MIN_TRADES = 3
FLAT = RiskManager(flat_overnight=True)
FAMILIES = {
    "moving_average": [MovingAverage(w) for w in (6, 12, 30, 60, 120)],
    "mean_reversion": [
        MeanReversion(w, Decimal(e))
        for w in (12, 30, 60)
        for e in ("1.0", "1.5", "2.0")
    ],
}


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def brokers(spreads):
    """Main costs at the measured spread, and stress with spread and carry x 1.5."""
    stressed = {key: (o * STRESS, c * STRESS) for key, (o, c) in spreads.items()}
    main = CostModel(annual_financing=CARRY)
    stress = CostModel(spread=main.spread * STRESS, annual_financing=CARRY * STRESS)
    return SimulatedBroker(main, spreads), SimulatedBroker(stress, stressed)


def described(rows):
    return [{**row, "selected": repr(row["selected"])} for row in rows]


def family(source, candidates, main, stress):
    """Stage 1 of one family: both cost scenarios, criteria and verdict."""
    runs = {}
    for name, broker in (("main", main), ("stress", stress)):
        select = grid_selector(candidates, main, WARMUP, MIN_TRADES, risk=FLAT)
        runs[name] = campaign(source, FOLDS, select, broker, main, WARMUP, risk=FLAT)
    measured = {name: criteria(rows) for name, rows in runs.items()}
    return {
        "folds": {name: described(rows) for name, rows in runs.items()},
        "criteria": measured,
        "met": checks(measured["main"], measured["stress"], len(FOLDS)),
        "verdict": verdict(measured["main"], measured["stress"], len(FOLDS)),
    }


def session_drift(source, main):
    """Buy-and-hold of one ounce held flat overnight, per fold: reported only."""
    results = walk_forward(source, FOLDS, lambda _: BuyAndHold(1), main, risk=FLAT)
    return {
        result["fold"].test_start.year: performance(result["journal"], Decimal(5000))[
            "return_pct"
        ]
        for result in results
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("store", type=Path, help="tick store (<data home>/XAUUSD)")
    args = parser.parse_args()
    ticks = JForexTicks(args.store, lock_of(args.store))
    source = FourHourBars.load(ticks, FOLDS[0].train_start, FOLDS[-1].test_end)
    main_broker, stress_broker = brokers(source.spreads)
    report = {
        "folds": [[f.train_start, f.test_start, f.test_end] for f in FOLDS],
        "costs": {
            "main": vars(main_broker.costs),
            "stress": vars(stress_broker.costs),
            "spread": "measured, x 1.5 under stress",
        },
        "warmup_bars": WARMUP,
        "families": {
            name: family(source, candidates, main_broker, stress_broker)
            for name, candidates in FAMILIES.items()
        },
        "flat_overnight_buy_and_hold_return_pct": session_drift(source, main_broker),
    }
    print(json.dumps(report, default=str, indent=2))


# ///////////////////////////////////////////////////////////////
# MAIN ENTRY POINT
# ///////////////////////////////////////////////////////////////

if __name__ == "__main__":
    main()
