# ///////////////////////////////////////////////////////////////
# DOMAIN/FEATURES - Variables of a model, from the closed sessions only
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Variables of a model, from the closed sessions only."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from collections.abc import Sequence
from statistics import fmean, stdev

# Local
from trading_framework.domain.market import Bar

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

NAMES = (
    "return_1",
    "return_2",
    "return_3",
    "return_4",
    "return_5",
    "overnight_gap",
    "open_to_close",
    "volatility_20",
    "distance_ma_20",
    "distance_ma_50",
    "zscore_20",
    "weekday",
)
HISTORY = 50  # closed sessions needed by the 50-session moving average


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def features(history: Sequence[Bar]) -> list[float]:
    """The variables of `NAMES`, known before the open of the next session."""
    if len(history) < HISTORY:
        raise ValueError(f"{HISTORY} previous sessions are required")
    closes = [float(bar.close) for bar in history[-HISTORY:]]
    returns = [b / a - 1 for a, b in zip(closes, closes[1:], strict=False)]
    last, eve = history[-1], history[-2]
    window = closes[-20:]
    spread = stdev(window)
    return [
        *reversed(returns[-5:]),
        float(last.open) / float(eve.close) - 1,
        float(last.close) / float(last.open) - 1,
        stdev(returns[-20:]),
        closes[-1] / fmean(window) - 1,
        closes[-1] / fmean(closes) - 1,
        (closes[-1] - fmean(window)) / spread if spread else 0.0,
        float(last.day.weekday()),
    ]


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["HISTORY", "NAMES", "features"]
