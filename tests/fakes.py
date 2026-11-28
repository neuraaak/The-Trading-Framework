# ///////////////////////////////////////////////////////////////
# FAKES - In-memory fakes of the application ports
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""In-memory fakes of the application ports."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

# Local
from trading_framework.domain.market import Bar
from trading_framework.domain.orders import Fill, Order, Timing

# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def daily_bars(prices, first=date(2024, 1, 1)):
    """One bar per calendar day; each price is used as both open and close."""
    return [
        Bar(first + timedelta(days=i), Decimal(p), Decimal(p))
        for i, p in enumerate(prices)
    ]


# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////


@dataclass(frozen=True)
class InMemoryBarSource:
    stored: list[Bar]

    def bars(self, start, end):
        return [bar for bar in self.stored if start <= bar.day <= end]


@dataclass(frozen=True)
class FlatBroker:
    """Fills at mid price plus a flat unit cost, without carry."""

    unit_cost: Decimal = Decimal(0)

    def quote(self, order: Order, bar: Bar) -> Fill:
        mid = bar.open if order.timing is Timing.OPEN else bar.close
        sign = 1 if order.quantity > 0 else -1
        return Fill(mid + sign * self.unit_cost, self.unit_cost)

    def carry(self, position, bar, next_day):  # noqa: ARG002
        return Decimal(0)
