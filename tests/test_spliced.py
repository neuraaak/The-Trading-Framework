"""Joining two sources at a switch date."""

from datetime import date

import pytest
from fakes import InMemoryBarSource, daily_bars

from trading_framework.infrastructure.data.spliced import SplicedSource

# Same calendar, distinct prices: the origin of each bar stays visible.
BEFORE = InMemoryBarSource(daily_bars([1] * 10))
AFTER = InMemoryBarSource(daily_bars([2] * 10))
SOURCE = SplicedSource(BEFORE, AFTER, date(2024, 1, 5))


def closes(start, end):
    return [int(bar.close) for bar in SOURCE.bars(start, end)]


def test_switches_source_on_the_switch_date():
    assert closes(date(2024, 1, 3), date(2024, 1, 7)) == [1, 1, 2, 2, 2]


def test_periods_on_one_side_read_one_source():
    assert closes(date(2024, 1, 1), date(2024, 1, 4)) == [1] * 4
    assert closes(date(2024, 1, 5), date(2024, 1, 6)) == [2] * 2


def test_rejects_a_reversed_period():
    with pytest.raises(ValueError, match="starts after its end"):
        SOURCE.bars(date(2024, 1, 6), date(2024, 1, 5))
