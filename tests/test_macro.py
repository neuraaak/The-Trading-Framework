# ///////////////////////////////////////////////////////////////
# TEST_MACRO
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Macroeconomic series: strict reading and point-in-time alignment (C1, C3)."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from datetime import UTC, date, datetime
from decimal import Decimal as D

# Third-party
import pytest

# Local
from trading_framework.domain.macro import after_business_days, first_minute, next_day
from trading_framework.domain.market import Bar, IntradayBar
from trading_framework.infrastructure.data import collect
from trading_framework.infrastructure.data.macro import read_ecb, read_fred
from trading_framework.infrastructure.data.sources import SOURCES

# ///////////////////////////////////////////////////////////////
# HELPERS
# ///////////////////////////////////////////////////////////////

KEY = "EXR.D.USD.EUR.SP00.A"


def at(day, hour=0):
    return datetime(2024, 1, day, hour, tzinfo=UTC)


# ///////////////////////////////////////////////////////////////
# POINT IN TIME (C3)
# ///////////////////////////////////////////////////////////////

# Thursday 4 to Wednesday 10 January 2024; Monday 8 is a holiday without a value.
REAL_RATE = [
    (date(2024, 1, 4), D("1.1")),
    (date(2024, 1, 5), D("1.2")),
    (date(2024, 1, 8), None),
    (date(2024, 1, 9), D("1.3")),
    (date(2024, 1, 10), D("1.4")),
]


def test_a_real_rate_is_read_from_the_second_business_day_after_it():
    published = after_business_days(REAL_RATE)
    assert published.at(at(8)) is None  # Thursday's value waits for Tuesday
    assert published.at(at(9)) == (date(2024, 1, 4), D("1.1"))
    # Friday's value: Monday is a holiday, so Tuesday then Wednesday.
    assert published.at(at(9, 23)) == (date(2024, 1, 4), D("1.1"))
    assert published.at(at(10)) == (date(2024, 1, 5), D("1.2"))
    # Past the last date, every weekday counts: Wednesday's value on Friday.
    assert published.at(at(11)) == (date(2024, 1, 9), D("1.3"))
    assert published.at(at(12)) == (date(2024, 1, 10), D("1.4"))


def test_an_exchange_rate_is_read_from_the_next_day():
    published = next_day(REAL_RATE)
    assert published.at(at(5)) == (date(2024, 1, 4), D("1.1"))
    # Monday 8 reads Friday: the holiday keeps the previous value.
    assert published.at(at(8)) == (date(2024, 1, 5), D("1.2"))
    assert published.at(at(9, 23)) == (date(2024, 1, 5), D("1.2"))  # not Tuesday's


def test_a_bar_reads_at_its_first_minute():
    assert first_minute(Bar(date(2024, 1, 9), D(1), D(1))) == at(9)
    bar = IntradayBar(date(2024, 1, 9), D(1), D(1), at(8, 23), False)
    assert first_minute(bar) == at(8, 23)


# ///////////////////////////////////////////////////////////////
# READING
# ///////////////////////////////////////////////////////////////


def test_fred_reads_an_empty_value_as_a_day_without_one(tmp_path):
    path = tmp_path / "f.csv"
    path.write_text("observation_date,DFII10\n2024-01-05,1.20\n2024-01-08,\n")
    assert read_fred(path, "DFII10") == [
        (date(2024, 1, 5), D("1.20")),
        (date(2024, 1, 8), None),
    ]


@pytest.mark.parametrize(
    "content",
    [
        "observation_date,DGS10\n2024-01-05,1.20\n",
        "observation_date,DFII10\n2024-01-05,1.20\n2024-01-05,1.30\n",
        "observation_date,DFII10\n2024-01-05,n/a\n",
        "observation_date,DFII10\n",
    ],
)
def test_fred_refuses_another_series_or_a_broken_file(tmp_path, content):
    path = tmp_path / "f.csv"
    path.write_text(content)
    with pytest.raises(ValueError):
        read_fred(path, "DFII10")


def test_ecb_reads_one_series_key(tmp_path):
    path = tmp_path / "e.csv"
    header = "KEY,FREQ,TIME_PERIOD,OBS_VALUE\n"
    path.write_text(header + f"{KEY},D,2024-01-05,1.0921\n")
    assert read_ecb(path, KEY) == [(date(2024, 1, 5), D("1.0921"))]
    path.write_text(header + "EXR.D.GBP.EUR.SP00.A,D,2024-01-05,0.86\n")
    with pytest.raises(ValueError, match="another series"):
        read_ecb(path, KEY)


@pytest.mark.parametrize("name", ["fred-dfii10", "ecb-eurusd"])
def test_a_modified_copy_is_refused(name):
    with pytest.raises(collect.FingerprintMismatch):
        collect.verify(b"observation_date,DFII10\n", SOURCES[name])
