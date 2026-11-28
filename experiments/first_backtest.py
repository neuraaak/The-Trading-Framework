# ///////////////////////////////////////////////////////////////
# EXPERIMENTS/FIRST_BACKTEST - First XAU/USD trial on daily UTC candles at mid price
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""First XAU/USD trial on daily UTC candles at mid price."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import argparse
import hashlib
import json
from datetime import date
from pathlib import Path

# Local
from trading_framework.application.backtest import CAPITAL, replay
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

START = date(2024, 1, 8)
END = date(2024, 3, 8)


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--start", type=date.fromisoformat, default=START)
    parser.add_argument("--end", type=date.fromisoformat, default=END)
    parser.add_argument(
        "--evaluation",
        type=date.fromisoformat,
        help="First quoted date to evaluate (70/30 split by default)",
    )
    args = parser.parse_args()
    bars = TouhidExport(args.csv.parent).bars(args.start, args.end)
    days = [bar.day for bar in bars]
    if args.evaluation is not None and args.evaluation not in days:
        parser.error("The first evaluation date must be a quoted date of the period")
    start = days.index(args.evaluation) if args.evaluation else len(bars) * 7 // 10
    ma20, broker = MovingAverage(20), SimulatedBroker()
    strategy = replay(bars, start, ma20, broker, context=ma20.context)
    reference = replay(bars, start, BuyAndHold(1), broker, context=ma20.context)
    report = {
        "sha256": hashlib.sha256(args.csv.read_bytes()).hexdigest(),
        "start": args.start,
        "end": args.end,
        "sessions": len(bars),
        "evaluation_start": bars[start].day,
        "evaluation_sessions": len(bars) - start,
        "capital_usd": CAPITAL,
        "spread_usd": SPREAD,
        "slippage_usd": SLIPPAGE,
        "strategy": strategy,
        "reference": reference,
        "gap_points": strategy["return_pct"] - reference["return_pct"],
    }
    print(json.dumps(report, default=str, indent=2))


# ///////////////////////////////////////////////////////////////
# MAIN ENTRY POINT
# ///////////////////////////////////////////////////////////////

if __name__ == "__main__":
    main()
