"""Two bar sources joined at a switch date, for histories spanning both."""

from dataclasses import dataclass
from datetime import date, timedelta

from trading_framework.application.ports import BarSource
from trading_framework.domain.market import Bar

__all__ = ["SplicedSource"]


@dataclass(frozen=True)
class SplicedSource:
    """Sessions of `before` until the eve of `switch`, then those of `after`."""

    before: BarSource
    after: BarSource
    switch: date

    def bars(self, start: date, end: date) -> list[Bar]:
        if start > end:
            raise ValueError("The period starts after its end")
        bars = []
        if start < self.switch:
            eve = self.switch - timedelta(days=1)
            bars += self.before.bars(start, min(end, eve))
        if end >= self.switch:
            bars += self.after.bars(max(start, self.switch), end)
        return bars
