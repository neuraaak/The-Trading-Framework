# ///////////////////////////////////////////////////////////////
# EXPERIMENTS/SHIFTS_2025
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Compare every admissible circular shift of the 2025 XAU/USD calendar."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import argparse
import csv
import sys
from datetime import date
from itertools import groupby
from pathlib import Path

# Local
from trading_framework.application.backtest import replay
from trading_framework.domain.strategies import MovingAverage
from trading_framework.infrastructure.data.touhid import TouhidExport
from trading_framework.infrastructure.execution.simulated import SimulatedBroker

# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def durations(targets):
    return sorted(sum(group) for target, group in groupby(targets) if target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_2024", type=Path)
    parser.add_argument("csv_2025", type=Path)
    args = parser.parse_args()
    source = TouhidExport(args.csv_2025.parent)
    warmup = source.bars(date(2024, 12, 9), date(2024, 12, 31))
    year = source.bars(date(2025, 1, 1), date(2025, 12, 31))
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(
        [
            "shift_sessions",
            "invested_days",
            "round_trips",
            "costs_usd",
            "return_pct",
            "max_drawdown_pct",
        ]
    )
    out.writerows(rotations(warmup, year))


def rotations(warmup, year):
    bars = warmup + year
    ma20, broker = MovingAverage(20), SimulatedBroker()
    observed = replay(bars, len(warmup), ma20, broker, context=ma20.context)
    calendar = [line["target"] for line in observed["journal"]]
    periods = durations(calendar)
    # The imposed calendar is keyed by the date of the last known close.
    eves = [bar.day for bar in bars[len(warmup) - 1 : -1]]
    for shift in range(len(year)):
        targets = calendar[-shift:] + calendar[:-shift]
        if durations(targets) != periods:
            continue
        table = dict(zip(eves, targets, strict=True))
        result = replay(
            bars,
            len(warmup),
            lambda h, table=table: table[h[-1].day],
            broker,
            context=ma20.context,
        )
        if (
            result["round_trips"] != observed["round_trips"]
            or result["costs_usd"] != observed["costs_usd"]
            or any(line["order"]["action"] == "refusal" for line in result["journal"])
        ):
            raise ValueError(f"Execution not comparable for shift {shift}")
        if shift == 0 and result != observed:
            raise ValueError(
                "The initial calendar does not reproduce the observed journal"
            )
        yield (
            shift,
            sum(targets),
            result["round_trips"],
            result["costs_usd"],
            result["return_pct"],
            result["max_drawdown_pct"],
        )


# ///////////////////////////////////////////////////////////////
# MAIN ENTRY POINT
# ///////////////////////////////////////////////////////////////

if __name__ == "__main__":
    main()
