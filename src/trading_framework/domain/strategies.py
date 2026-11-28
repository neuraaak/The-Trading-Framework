# ///////////////////////////////////////////////////////////////
# DOMAIN/STRATEGIES
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Deterministic strategies: a target position computed from closed sessions only."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from decimal import Decimal
from statistics import stdev

# Local
from trading_framework.domain.market import Bar
from trading_framework.domain.orders import Quantity

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

# Receives the sessions closed before the open to execute; the last one is the eve.
type Strategy = Callable[[Sequence[Bar]], Quantity]


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def moving_average(history: Sequence[Bar], window: int) -> Decimal:
    """Arithmetic mean of the last `window` closes, eve included."""
    if len(history) < window:
        raise ValueError(f"{window} previous closes are required")
    return sum((bar.close for bar in history[-window:]), Decimal(0)) / window


# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////


@dataclass(frozen=True)
class MovingAverage:
    """One ounce when the eve's close is above its moving average, otherwise zero."""

    window: int = 20

    def __call__(self, history: Sequence[Bar]) -> int:
        return int(history[-1].close > moving_average(history, self.window))

    def context(self, history: Sequence[Bar]) -> dict[str, Decimal]:
        """Indicator logged with each decision."""
        return {f"moving_average_{self.window}": moving_average(history, self.window)}


@dataclass(frozen=True)
class BuyAndHold:
    """Holds a fixed quantity over the whole evaluated period."""

    quantity: Quantity = 1

    def __call__(self, history: Sequence[Bar]) -> Quantity:  # noqa: ARG002
        return self.quantity


@dataclass(frozen=True)
class MeanReversion:
    """Long one ounce while the close stays below its moving average.

    One ounce from a close `entry` standard deviations below its moving average,
    until a close back at or above that average.

    The position is rebuilt from the closes alone: walking back from the eve, the
    last entry or exit signal decides, and none means no position.
    """

    window: int = 20
    entry: Decimal = Decimal(2)

    def __call__(self, history: Sequence[Bar]) -> int:
        if len(history) < self.window:
            raise ValueError(f"{self.window} previous closes are required")
        for end in range(len(history), self.window - 1, -1):
            closes = [bar.close for bar in history[end - self.window : end]]
            mean = sum(closes, Decimal(0)) / self.window
            if closes[-1] >= mean:
                return 0
            if closes[-1] <= mean - self.entry * stdev(closes):
                return 1
        return 0


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = [
    "BuyAndHold",
    "MeanReversion",
    "MovingAverage",
    "Strategy",
    "moving_average",
]
