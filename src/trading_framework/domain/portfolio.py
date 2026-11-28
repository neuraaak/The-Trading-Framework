# ///////////////////////////////////////////////////////////////
# DOMAIN/PORTFOLIO - Cash and position of a single-instrument portfolio
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Cash and position of a single-instrument portfolio."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from dataclasses import dataclass
from decimal import Decimal

# Local
from trading_framework.domain.orders import Quantity

# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////


@dataclass
class Portfolio:
    cash: Decimal
    position: Quantity = 0

    def move_to(self, target: Quantity, price: Decimal) -> None:
        """Trade up to `target` at `price`; the target is kept as given, not summed."""
        self.cash -= (target - self.position) * price
        self.position = target

    def charge(self, amount: Decimal) -> None:
        self.cash -= amount

    def value(self, price: Decimal) -> Decimal:
        return self.cash + self.position * price


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["Portfolio"]
