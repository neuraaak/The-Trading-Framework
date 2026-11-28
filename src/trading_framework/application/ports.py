# ///////////////////////////////////////////////////////////////
# APPLICATION/PORTS - Ports: what the use cases expect from data providers and brokers
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Ports: what the use cases expect from data providers and brokers."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from datetime import date
from decimal import Decimal
from typing import Protocol

# Local
from trading_framework.domain.market import Bar
from trading_framework.domain.orders import Fill, Order, Quantity

# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////


class BarSource(Protocol):
    def bars(self, start: date, end: date) -> list[Bar]:
        """Every session from `start` to `end`, checked against the source calendar."""
        ...


class Broker(Protocol):
    def quote(self, order: Order, bar: Bar) -> Fill:
        """Price obtained for `order` on `bar`; in simulation, quote and fill coincide."""
        ...

    def carry(self, position: Quantity, bar: Bar, next_day: date) -> Decimal:
        """Financing charged from the close of `bar` to the open of `next_day`."""
        ...


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["BarSource", "Broker"]
