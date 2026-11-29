# ///////////////////////////////////////////////////////////////
# EXECUTION/SIMULATED
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Simulated broker: a fully funded spot gold CFD, filled at mid price plus costs."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

# Local
from trading_framework.domain.market import Bar
from trading_framework.domain.orders import Fill, Order, Quantity, Timing

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

SPREAD = Decimal("0.40")
SLIPPAGE = Decimal("0.10")


# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////


@dataclass(frozen=True)
class CostModel:
    """Costs in USD per ounce; the defaults are those of the archived workstreams.

    `annual_financing` is the rate applied to the value of the position held from
    one close to the next open, for example Decimal("0.05") for 5 %.
    """

    spread: Decimal = SPREAD
    slippage: Decimal = SLIPPAGE
    commission: Decimal = Decimal(0)
    annual_financing: Decimal = Decimal(0)

    def __post_init__(self) -> None:
        if min(self.spread, self.slippage, self.commission, self.annual_financing) < 0:
            raise ValueError("Simulated costs cannot be negative")

    @property
    def per_execution(self) -> Decimal:
        """Adverse gap from the mid price, applied once per executed ounce."""
        return self.spread / 2 + self.slippage + self.commission

    def with_spread(self, spread: Decimal) -> Decimal:
        """Adverse gap of one execution at a measured `spread`."""
        return spread / 2 + self.slippage + self.commission


@dataclass(frozen=True)
class SimulatedBroker:
    """Fills at mid price plus the costs; `spreads` holds the measured spread of each
    bar, at its open and at its close, keyed by its day or by the first minute of an
    intraday bar; the cost model's spread covers the bars it lacks.
    """

    costs: CostModel = CostModel()
    spreads: Mapping[date, tuple[Decimal, Decimal]] = field(default_factory=dict)

    def quote(self, order: Order, bar: Bar) -> Fill:
        at_open = order.timing is Timing.OPEN
        mid = bar.open if at_open else bar.close
        measured = self.spreads.get(bar.day if bar.time is None else bar.time)
        if measured is None:
            cost = self.costs.per_execution
        else:
            cost = self.costs.with_spread(measured[0] if at_open else measured[1])
        return Fill(mid + cost if order.quantity > 0 else mid - cost, cost)

    def carry(self, position: Quantity, bar: Bar, next_day: date) -> Decimal:
        """Financing of the position held from this session to the next one.

        shortcut: one night per calendar day, no broker triple night; replace with
        the swap calendar of the chosen broker.
        """
        nights = (next_day - bar.day).days
        return position * bar.close * self.costs.annual_financing * nights / 365


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["SLIPPAGE", "SPREAD", "CostModel", "SimulatedBroker"]
