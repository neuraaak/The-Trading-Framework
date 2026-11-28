# ///////////////////////////////////////////////////////////////
# EXPERIMENTS/COST_SENSITIVITY
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Sensitivity of the 2024 and 2025 gaps to the spread and the CFD carry rate."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import argparse
import csv
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

# Local
from trading_framework.application.backtest import run_backtest
from trading_framework.domain.metrics import financing
from trading_framework.domain.strategies import BuyAndHold, MovingAverage
from trading_framework.infrastructure.data.touhid import TouhidExport
from trading_framework.infrastructure.execution.simulated import (
    CostModel,
    SimulatedBroker,
)

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

SPREADS = ("0.40", "0.60")
RATES = ("0", "0.025", "0.05", "0.075")
PORTFOLIOS = {
    "ma20": MovingAverage(20),
    "buy_hold_1": BuyAndHold(1),
    "buy_hold_0_66": BuyAndHold(Decimal("0.66")),
}
PERIODS = {
    2024: (date(2024, 1, 8), date(2024, 3, 11), date(2024, 12, 31)),
    2025: (date(2024, 12, 9), date(2025, 1, 1), date(2025, 12, 31)),
}


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_2024", type=Path)
    parser.add_argument("csv_2025", type=Path)
    args = parser.parse_args()
    source = TouhidExport(args.csv_2025.parent)
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(
        (
            "period",
            "spread_usd",
            "annual_financing",
            "portfolio",
            "return_pct",
            "financing_usd",
            "costs_usd",
        )
    )
    for period, dates in PERIODS.items():
        for spread in SPREADS:
            for rate in RATES:
                costs = CostModel(
                    spread=Decimal(spread), annual_financing=Decimal(rate)
                )
                for name, strategy in PORTFOLIOS.items():
                    r = run_backtest(source, *dates, strategy, SimulatedBroker(costs))
                    out.writerow(
                        (
                            period,
                            spread,
                            rate,
                            name,
                            round(r["return_pct"], 4),
                            round(financing(r["journal"]), 2),
                            r["costs_usd"],
                        )
                    )


# ///////////////////////////////////////////////////////////////
# MAIN ENTRY POINT
# ///////////////////////////////////////////////////////////////

if __name__ == "__main__":
    main()
