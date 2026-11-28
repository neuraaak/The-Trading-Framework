# ///////////////////////////////////////////////////////////////
# DOMAIN/RISK - Independent risk manager with a veto on every simulated order
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Independent risk manager with a veto on every simulated order."""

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


@dataclass(frozen=True)
class RiskManager:
    """Limits checked before any execution: no leverage and no short selling."""

    max_position: Quantity = 1

    def veto(
        self, position: Quantity, quantity: Quantity, price: Decimal, cash: Decimal
    ) -> str | None:
        """Return the refusal reason, or None when the order is allowed."""
        target = position + quantity
        if target < 0:
            return "short sale"
        if target > self.max_position:
            return "maximum position exceeded"
        if quantity > 0 and cash < quantity * price:
            return "insufficient cash"
        return None


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["RiskManager"]
