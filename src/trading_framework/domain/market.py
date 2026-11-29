# ///////////////////////////////////////////////////////////////
# DOMAIN/MARKET - Market data as seen by strategies and the backtest
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Market data as seen by strategies and the backtest."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from datetime import date, datetime
from decimal import Decimal
from typing import NamedTuple

# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////


class Bar(NamedTuple):
    """One daily UTC session at mid price; it ends its own session."""

    day: date
    open: Decimal
    close: Decimal

    @property
    def time(self) -> datetime | None:
        """The first minute of an intraday bar; a daily bar has none."""
        return None

    @property
    def last_of_session(self) -> bool:
        """Whether the pause or the weekend follows this bar."""
        return True


class IntradayBar(Bar):
    """A bar inside one session, from `time`, its first minute.

    `day` is the UTC date its session ends on, which counts the carry nights. The
    tuple keeps the three fields of a daily bar, so it compares and serialises as
    one; `time` and `last_of_session` stay attributes.
    """

    _time: datetime
    _last: bool

    def __new__(
        cls, day: date, open: Decimal, close: Decimal, time: datetime, last: bool
    ) -> "IntradayBar":
        bar = super().__new__(cls, day, open, close)
        bar._time, bar._last = time, last
        return bar

    @property
    def time(self) -> datetime:
        return self._time

    @property
    def last_of_session(self) -> bool:
        return self._last


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["Bar", "IntradayBar"]
