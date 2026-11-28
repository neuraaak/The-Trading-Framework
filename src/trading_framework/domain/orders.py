"""Orders and executions, in ounces and USD."""

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

__all__ = ["Fill", "Order", "Quantity", "Timing"]

type Quantity = Decimal | int


class Timing(Enum):
    OPEN = "open"
    CLOSE = "close"


@dataclass(frozen=True)
class Order:
    """Signed quantity to trade: positive buys, negative sells."""

    quantity: Quantity
    timing: Timing


@dataclass(frozen=True)
class Fill:
    """Price per ounce, costs included, and the unit cost it contains."""

    price: Decimal
    unit_cost: Decimal
