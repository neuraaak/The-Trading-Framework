# ///////////////////////////////////////////////////////////////
# TEST_JFOREX
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""JForex tick exports: strict reading, complete days, lock and derived scopes."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from datetime import date
from decimal import Decimal as D
from pathlib import Path

# Third-party
import pytest

# Local
from trading_framework.infrastructure.data.home import data_home
from trading_framework.infrastructure.data.jforex import (
    HEADER,
    DivergentDay,
    JForexTicks,
    export_days,
    import_exports,
)

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

# Day 2 is framed by a tick on day 1 and one on day 3: only day 2 is complete.
LINES = [
    "2024.01.01 23:59:59.000;100.002;100.000;0.00012;0.00012",
    "2024.01.02 00:00:00.100;100.004;100.001;0.00012;0.00036",
    "2024.01.02 00:00:30.200;101;100.990;0.00012;0.00012",
    "2024.01.02 00:02:10.000;99.500;99.450;0.5;0.00012",
    "2024.01.03 00:00:00.000;99.000;98.990;0.00012;0.00012",
]


# ///////////////////////////////////////////////////////////////
# HELPERS
# ///////////////////////////////////////////////////////////////


def export(tmp_path, lines, name="export.csv", newline="\r\n"):
    path = tmp_path / name
    path.write_bytes(newline.join([HEADER, *lines, ""]).encode("ascii"))
    return path


def days_of(path):
    return {day: ticks.height for day, ticks in export_days(path)}


# ///////////////////////////////////////////////////////////////
# TESTS
# ///////////////////////////////////////////////////////////////


def test_reads_ticks_with_integer_prices(tmp_path):
    [(day, ticks)] = export_days(export(tmp_path, LINES))
    assert (day, ticks.height) == (date(2024, 1, 2), 3)
    assert ticks["ask"][1] == D("101.000")
    assert ticks["time"][0].isoformat() == "2024-01-02T00:00:00.100000+00:00"


@pytest.mark.parametrize(
    ("line", "reason"),
    [
        ("2024.01.02 00:00:01.000;100,004;100,001;0,00012;0,00012", "malformed"),
        ("2024.01.02 00:00:01.000;100.0041;100.001;0.00012;0.00012", "malformed"),
        ("2024.01.02 00:00:01.000;100.004;100.001;0.00012", "malformed"),
        ("2024.01.02 00:00:00.050;100.004;100.001;0.00012;0.00012", "order"),
        ("2024.01.02 00:00:01.000;100.000;100.001;0.00012;0.00012", "ask below"),
        ("2024.01.01 23:00:00.000;100.004;100.001;0.00012;0.00012", "order"),
    ],
)
def test_rejects_inconsistent_lines(tmp_path, line, reason):
    path = export(tmp_path, [*LINES[:2], line])
    with pytest.raises(ValueError, match=reason):
        days_of(path)


def test_rejects_another_time_zone(tmp_path):
    path = tmp_path / "eet.csv"
    path.write_text(HEADER.replace("UTC", "EET") + "\n", encoding="ascii")
    with pytest.raises(ValueError, match="header"):
        days_of(path)


def test_only_framed_days_are_complete(tmp_path):
    assert days_of(export(tmp_path, LINES)) == {date(2024, 1, 2): 3}
    assert days_of(export(tmp_path, LINES[1:4])) == {}


def test_closed_day_inside_an_export_is_complete_and_empty(tmp_path):
    lines = [LINES[0], LINES[4], "2024.01.04 00:00:00.000;99.000;98.990;0.1;0.1"]
    assert days_of(export(tmp_path, lines)) == {
        date(2024, 1, 2): 0,
        date(2024, 1, 3): 1,
    }


def store_of(tmp_path):
    return tmp_path / "store", tmp_path / "XAUUSD-ticks.lock"


def test_import_pins_days_and_derives_bars(tmp_path):
    store, lock = store_of(tmp_path)
    path = export(tmp_path, LINES)
    report = import_exports([path], store, lock)
    assert report == {"imported": [date(2024, 1, 2)], "identical": []}
    assert not path.exists()
    assert lock.read_text(encoding="utf-8").splitlines()[1].startswith("2024-01-02 3 ")
    source = JForexTicks(store, lock)
    minutes = source.minutes(date(2024, 1, 2), date(2024, 1, 2))
    # Two ticks in minute 0, none in minute 1, one in minute 2: two bars.
    assert minutes["open"].to_list() == [D("100.0025"), D("99.4750")]
    assert minutes["close"].to_list() == [D("100.9950"), D("99.4750")]
    assert minutes["ticks"].to_list() == [2, 1]
    assert source.bars(date(2024, 1, 2), date(2024, 1, 2)) == [
        (date(2024, 1, 2), D("100.0025"), D("99.4750"))
    ]
    # Spread of the first minute (two ticks) and of the last one (one tick).
    assert source.spreads(date(2024, 1, 2), date(2024, 1, 2)) == {
        date(2024, 1, 2): (D("0.0065"), D("0.05"))
    }


def test_same_day_from_another_export_is_identical(tmp_path):
    store, lock = store_of(tmp_path)
    import_exports([export(tmp_path, LINES)], store, lock)
    # Other margins and line endings: the day's ticks, and so its digest, stay.
    wider = ["2024.01.01 12:00:00.000;100.002;100.000;0.00012;0.00012", *LINES]
    again = export(tmp_path, wider, "wider.csv", newline="\n")
    assert import_exports([again], store, lock)["identical"] == [date(2024, 1, 2)]


def test_divergent_day_stops_and_keeps_the_store(tmp_path):
    store, lock = store_of(tmp_path)
    import_exports([export(tmp_path, LINES)], store, lock)
    stored = (store / "ticks" / "2024" / "01" / "02.parquet").read_bytes()
    changed = [*LINES[:2], LINES[2].replace("101;", "102;"), *LINES[3:]]
    path = export(tmp_path, changed, "changed.csv")
    with pytest.raises(DivergentDay, match="2024-01-02"):
        import_exports([path], store, lock)
    assert (store / "ticks" / "2024" / "01" / "02.parquet").read_bytes() == stored
    assert path.exists()


def test_days_missing_from_the_lock_are_an_error(tmp_path):
    store, lock = store_of(tmp_path)
    import_exports([export(tmp_path, LINES)], store, lock)
    with pytest.raises(ValueError, match="not imported, from 2024-01-03"):
        JForexTicks(store, lock).bars(date(2024, 1, 2), date(2024, 1, 3))


def test_daily_file_per_year(tmp_path):
    store, lock = store_of(tmp_path)
    import_exports([export(tmp_path, LINES)], store, lock)
    daily = JForexTicks(store, lock).daily(date(2024, 1, 2), date(2024, 1, 2))
    assert daily.select("day", "open", "close", "ticks").rows() == [
        (date(2024, 1, 2), D("100.0025"), D("99.4750"), 3)
    ]
    assert (store / "daily" / "2024.parquet").exists()


def test_data_home(monkeypatch, tmp_path):
    monkeypatch.setenv("TTF_DATA_HOME", str(tmp_path))
    assert data_home() == tmp_path
    monkeypatch.delenv("TTF_DATA_HOME")
    assert data_home() == Path.home() / ".the-trading-framework"


def test_late_malformed_line_rejects_the_whole_export(tmp_path):
    store, lock = store_of(tmp_path)
    late = [*LINES, "2024.01.04 00:00:00.000;99,000;98,990;0,1;0,1"]
    path = export(tmp_path, late)
    with pytest.raises(ValueError, match="malformed line 7"):
        import_exports([path], store, lock)
    assert path.exists()
    assert not lock.exists()
    assert not any(path.is_file() for path in store.rglob("*"))
