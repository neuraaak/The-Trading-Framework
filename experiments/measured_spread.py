# ///////////////////////////////////////////////////////////////
# EXPERIMENTS/MEASURED_SPREAD
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Both walk-forward campaigns at the spread measured where each order fills."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import argparse
import json
from datetime import date
from decimal import Decimal
from pathlib import Path
from statistics import median, quantiles

# Experiments of this folder
import mean_reversion as mr_campaign
import walk_forward as ma_campaign
from tick_replay import TICKS_FROM

# Local
from trading_framework.infrastructure.data.ev import EvExport
from trading_framework.infrastructure.data.jforex import JForexTicks, lock_of
from trading_framework.infrastructure.data.spliced import SplicedSource
from trading_framework.infrastructure.execution.simulated import SimulatedBroker

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

MEASURED_TO = date(2025, 12, 31)
STRESS_FACTOR = Decimal("1.5")


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def statistics(spreads):
    """Median and ninth decile of the open and close spreads, per year."""
    years = sorted({day.year for day in spreads})
    report = {}
    for year in years:
        opens = [o for day, (o, _) in spreads.items() if day.year == year]
        closes = [c for day, (_, c) in spreads.items() if day.year == year]
        report[year] = {
            "sessions": len(opens),
            "open_median": median(opens),
            "open_p90": quantiles(opens, n=10)[-1],
            "close_median": median(closes),
            "close_p90": quantiles(closes, n=10)[-1],
        }
    return report


def campaigns(source, brokers):
    """Folds, criteria and verdict of both campaigns with the given brokers."""
    ma = {name: ma_campaign.scenario(source, b) for name, b in brokers.items()}
    mr = {
        name: mr_campaign.scenario(source, b, brokers["main"])
        for name, b in brokers.items()
    }
    ma_c = {name: ma_campaign.criteria(folds) for name, folds in ma.items()}
    mr_c = {name: mr_campaign.with_s8(folds) for name, folds in mr.items()}
    return {
        "moving_average": {
            "folds": ma,
            "criteria": ma_c,
            "verdict": ma_campaign.verdict(ma_c["main"], ma_c["stress"]),
        },
        "mean_reversion": {
            "folds": mr,
            "criteria": mr_c,
            "verdict": mr_campaign.verdict(mr_c["main"], mr_c["stress"]),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="local data folder (.tmp/dukascopy)")
    parser.add_argument("store", type=Path, help="tick store (<data home>/XAUUSD)")
    args = parser.parse_args()
    ticks = JForexTicks(args.store, lock_of(args.store))
    source = SplicedSource(EvExport(args.folder), ticks, TICKS_FROM)
    spreads = ticks.spreads(TICKS_FROM, MEASURED_TO)
    stressed = {
        day: (o * STRESS_FACTOR, c * STRESS_FACTOR) for day, (o, c) in spreads.items()
    }
    costs = ma_campaign.SCENARIOS
    measured = {
        "main": SimulatedBroker(costs["main"], spreads),
        "stress": SimulatedBroker(costs["stress"], stressed),
    }
    fixed = {name: SimulatedBroker(c) for name, c in costs.items()}
    report = {
        "spreads": statistics(spreads),
        "stress_factor": STRESS_FACTOR,
        "fallback_costs": {name: vars(c) for name, c in costs.items()},
        "measured": campaigns(source, measured),
        "fixed": campaigns(source, fixed),
    }
    print(json.dumps(report, default=str, indent=2))


# ///////////////////////////////////////////////////////////////
# MAIN ENTRY POINT
# ///////////////////////////////////////////////////////////////

if __name__ == "__main__":
    main()
