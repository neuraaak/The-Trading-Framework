# ///////////////////////////////////////////////////////////////
# EXPERIMENTS/SHIFTS_2020_2023
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Replay the four years from the EV Trading Labs D1 UTC files."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import argparse
import csv
import sys
from pathlib import Path

# Experiments of this folder
from shifts_2025 import rotations

# Local
from trading_framework.infrastructure.data.ev import EvExport

# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    source = EvExport(parser.parse_args().folder)
    previous = source.year(2019)
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(
        (
            "year",
            "shift",
            "invested_days",
            "round_trips",
            "costs_usd",
            "return_pct",
            "max_drawdown_pct",
        )
    )
    for year in range(2020, 2024):
        current = source.year(year)
        for line in rotations(previous[-20:], current):
            out.writerow((year, *line))
        previous = current


# ///////////////////////////////////////////////////////////////
# MAIN ENTRY POINT
# ///////////////////////////////////////////////////////////////

if __name__ == "__main__":
    main()
