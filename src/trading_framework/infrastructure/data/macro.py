# ///////////////////////////////////////////////////////////////
# DATA/MACRO
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Daily macroeconomic series: FRED graph CSV files and ECB data-only CSV files."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import csv
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

# Local
from trading_framework.domain.macro import Observations

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

ECB_COLUMNS = ["KEY", "TIME_PERIOD", "OBS_VALUE"]


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def _checked(rows: list[tuple[str, str]], name: str) -> Observations:
    """Dates unique and increasing, values numbers or empty for a day without one."""
    observations = []
    for day, value in rows:
        try:
            parsed = (date.fromisoformat(day), Decimal(value) if value else None)
        except (ValueError, InvalidOperation) as error:
            raise ValueError(f"{name}: unreadable row {day!r}, {value!r}") from error
        if observations and parsed[0] <= observations[-1][0]:
            raise ValueError(f"{name}: dates not increasing at {day}")
        observations.append(parsed)
    if not observations:
        raise ValueError(f"{name}: no observation")
    return observations


def read_fred(path: Path, series: str) -> Observations:
    """A FRED graph CSV of one series: observation_date, then the series."""
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.reader(file)
        if next(reader, None) != ["observation_date", series]:
            raise ValueError(f"{path.name}: not a FRED file of {series}")
        return _checked([(row[0], row[1]) for row in reader], path.name)


def read_ecb(path: Path, key: str) -> Observations:
    """An ECB data-only CSV of one series key."""
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if not set(ECB_COLUMNS) <= set(reader.fieldnames or []):
            raise ValueError(f"{path.name}: not an ECB data-only file")
        rows = list(reader)
    if any(row["KEY"] != key for row in rows):
        raise ValueError(f"{path.name}: rows of another series than {key}")
    return _checked([(row["TIME_PERIOD"], row["OBS_VALUE"]) for row in rows], path.name)


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["read_ecb", "read_fred"]
