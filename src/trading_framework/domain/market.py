"""Market data as seen by strategies and the backtest."""

from datetime import date
from decimal import Decimal
from typing import NamedTuple

__all__ = ["Bar"]


class Bar(NamedTuple):
    """One daily UTC session at mid price."""

    day: date
    open: Decimal
    close: Decimal
