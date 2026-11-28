"""Replay the four years from the EV Trading Labs D1 UTC files."""

import argparse
import csv
import sys
from pathlib import Path

from shifts_2025 import rotations

from trading_framework.infrastructure.data.ev import EvExport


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


if __name__ == "__main__":
    main()
