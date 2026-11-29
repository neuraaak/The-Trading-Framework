# ///////////////////////////////////////////////////////////////
# DOMAIN/RISK - Independent risk manager with a veto on every simulated order
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Independent risk manager: a veto on every order, and exits it can force.

The limits are checked on the closed sessions only, like the strategies: a
stop or the drawdown limit seen at a close forces the exit at the next open.
"""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from dataclasses import dataclass, field
from decimal import Decimal

# Local
from trading_framework.domain.orders import Quantity

# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////


@dataclass(frozen=True)
class RiskManager:
    """Limits checked before any execution: no leverage and no short selling.

    `stop_loss` and `take_profit` are shares of the entry price, `max_drawdown` a
    share of the highest account value; None turns a limit off. `halted` is the
    manual kill switch.
    """

    max_position: Quantity = 1
    stop_loss: Decimal | None = None
    take_profit: Decimal | None = None
    max_drawdown: Decimal | None = None
    halted: bool = False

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

    def guard(self, capital: Decimal) -> "Guard":
        """The state of these limits over one run, from `capital`."""
        return Guard(self, capital, "kill switch" if self.halted else None)


@dataclass
class Guard:
    """Limits of a `RiskManager` followed session by session over one run."""

    limits: RiskManager
    peak: Decimal
    halt: str | None = None  # the kill switch, once engaged, stays for the run
    exit: str | None = None  # a stop seen at the last close
    waiting: str | None = None  # entries blocked until the strategy targets 0
    entry: Decimal | None = field(default=None)

    def target(self, wanted: Quantity) -> tuple[Quantity, str | None]:
        """The target allowed at this open, and the reason when it differs."""
        if self.halt:
            return 0, self.halt if wanted else None
        if self.exit:
            self.waiting, self.exit = self.exit, None
        if self.waiting:
            if not wanted:
                self.waiting = None
                return 0, None
            return 0, self.waiting
        return wanted, None

    def opened(self, position: Quantity, bought: Decimal | None) -> None:
        """Record the entry price after the open: the fill of the last purchase."""
        if not position:
            self.entry = None
        elif bought is not None:
            self.entry = bought

    def closed(self, close: Decimal, value: Decimal) -> None:
        """Check the limits on this close; a breach acts at the next open."""
        self.peak = max(self.peak, value)
        limits = self.limits
        if limits.max_drawdown is not None and value <= self.peak * (
            1 - limits.max_drawdown
        ):
            self.halt = self.halt or "drawdown limit"
        if self.entry is None:
            return
        if limits.stop_loss is not None and close <= self.entry * (
            1 - limits.stop_loss
        ):
            self.exit = "stop-loss"
        elif limits.take_profit is not None and close >= self.entry * (
            1 + limits.take_profit
        ):
            self.exit = "take-profit"


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["Guard", "RiskManager"]
