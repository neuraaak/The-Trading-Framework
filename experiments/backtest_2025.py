# ///////////////////////////////////////////////////////////////
# EXPERIMENTS/BACKTEST_2025
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Replay the frozen strategy and its two references on the 2025 quotes."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import argparse
import hashlib
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

# Local
from trading_framework.application.backtest import CAPITAL, run_backtest
from trading_framework.domain.strategies import BuyAndHold, MovingAverage
from trading_framework.infrastructure.data.touhid import TouhidExport
from trading_framework.infrastructure.execution.simulated import (
    SLIPPAGE,
    SPREAD,
    SimulatedBroker,
)

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

WARMUP_START, START, END = date(2024, 12, 9), date(2025, 1, 1), date(2025, 12, 31)


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_2024", type=Path)
    parser.add_argument("csv_2025", type=Path)
    args = parser.parse_args()
    source = TouhidExport(args.csv_2025.parent)
    bars = source.bars(WARMUP_START, END)
    warmup = [bar for bar in bars if bar.day < START]
    ma20, broker = MovingAverage(20), SimulatedBroker()

    def run(strategy):
        return run_backtest(
            source, WARMUP_START, START, END, strategy, broker, context=ma20.context
        )

    report = {
        "sources_sha256": {
            f.name: hashlib.sha256(f.read_bytes()).hexdigest()
            for f in (args.csv_2024, args.csv_2025)
        },
        "first_close": warmup[0].day,
        "warmup_closes": len(warmup),
        "evaluation_start": bars[len(warmup)].day,
        "evaluation_end": bars[-1].day,
        "evaluation_sessions": len(bars) - len(warmup),
        "capital_usd": CAPITAL,
        "spread_usd": SPREAD,
        "slippage_usd": SLIPPAGE,
        "strategy": run(ma20),
        "reference": run(BuyAndHold(1)),
        "reduced_reference": run(BuyAndHold(Decimal("0.66"))),
    }
    print(json.dumps(report, default=str, indent=2))


# ///////////////////////////////////////////////////////////////
# MAIN ENTRY POINT
# ///////////////////////////////////////////////////////////////

if __name__ == "__main__":
    main()
