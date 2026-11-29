# ///////////////////////////////////////////////////////////////
# DATA/JFOREX
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""XAU/USD tick exports of JForex: strict reading, complete UTC days, Parquet store.

The exports are made by hand in JForex (Dukascopy), in UTC, with a decimal point
and `;` between columns, from one day to a whole year. They are read one UTC day
at a time, so a year never sits in memory. Only the days an export fully covers
are imported: one tick before the day and one after it. Each imported day is
pinned in the store's lock file by its tick count and the SHA-256 of its
normalised ticks.
"""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import hashlib
import io
import shutil
from collections.abc import Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, time, timedelta
from decimal import Decimal
from itertools import groupby
from pathlib import Path
from typing import Any

# Third-party
import polars as pl

# Local
from trading_framework.domain.market import Bar, IntradayBar

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

HEADER = "Time (UTC);Ask;Bid;AskVolume;BidVolume"
COLUMNS = ["time", "ask", "bid", "ask_volume", "bid_volume"]
# Anchored patterns: a value polars would silently truncate is rejected first.
PATTERNS = {
    "time": r"^\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2}\.\d{3}$",
    "ask": r"^\d+(\.\d{1,3})?$",
    "bid": r"^\d+(\.\d{1,3})?$",
    "ask_volume": r"^\d+(\.\d{1,5})?$",
    "bid_volume": r"^\d+(\.\d{1,5})?$",
}
PRICE, VOLUME, MID = pl.Decimal(12, 3), pl.Decimal(16, 5), pl.Decimal(38, 4)
# A session ends on a gap of more than 30 minutes starting in this UTC window: the
# daily pause or the weekend (docs/workstreams/horizons.md).
SESSION_GAP = timedelta(minutes=30)
PAUSE_FROM, PAUSE_TO = time(20, 30), time(23, 0)


# ///////////////////////////////////////////////////////////////
# EXCEPTIONS
# ///////////////////////////////////////////////////////////////


class DivergentDay(ValueError):
    """An export holds a day whose ticks differ from the version pinned in the lock."""


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def _parse(lines: list[str], name: str, first: int) -> pl.DataFrame:
    """Typed ticks of consecutive lines, the first being line `first` of the file."""
    try:
        raw = pl.read_csv(
            io.StringIO("".join(lines)),
            separator=";",
            has_header=False,
            infer_schema=False,
            new_columns=COLUMNS,
        )
    except pl.exceptions.PolarsError as error:
        raise ValueError(f"{name}: malformed lines from {first}") from error
    valid = pl.all_horizontal(
        pl.col(column).fill_null("").str.contains(pattern)
        for column, pattern in PATTERNS.items()
    )
    bad = raw.with_row_index("line", offset=first).filter(~valid)
    if bad.height:
        raise ValueError(f"{name}: malformed line {bad['line'][0]}")
    ticks = raw.select(
        pl.col("time").str.to_datetime(
            "%Y.%m.%d %H:%M:%S%.3f", time_unit="ms", time_zone="UTC"
        ),
        pl.col("ask", "bid").cast(PRICE),
        pl.col("ask_volume", "bid_volume").cast(VOLUME),
    )
    if not ticks["time"].is_sorted():
        raise ValueError(f"{name}: ticks out of chronological order from line {first}")
    if (ticks["ask"] < ticks["bid"]).any():
        raise ValueError(f"{name}: ask below bid from line {first}")
    return ticks


def export_days(path: Path) -> Iterator[tuple[date, pl.DataFrame]]:
    """Complete UTC days of an export, in order, closed days included.

    A day is complete when the export holds a tick before it and one after it.
    The file is read one day at a time; a malformed line raises when reached, so
    a caller rejecting the whole file must consume every day before storing any.
    """
    with path.open(encoding="ascii", newline="") as f:
        header = f.readline().rstrip("\r\n")
        if header != HEADER:
            raise ValueError(f"{path.name}: header {header!r}, expected {HEADER!r}")
        numbered = ((n, line) for n, line in enumerate(f, start=2) if line.strip())
        previous: tuple[date, pl.DataFrame] | None = None
        framed = False  # the previous day has a tick before it
        for _, group in groupby(numbered, key=lambda item: item[1][:10]):
            items = list(group)
            ticks = _parse([line for _, line in items], path.name, items[0][0])
            day = ticks["time"][0].date()
            if previous is not None:
                before, before_ticks = previous
                if ticks["time"][0] < before_ticks["time"][-1]:
                    raise ValueError(
                        f"{path.name}: ticks out of chronological order "
                        f"from line {items[0][0]}"
                    )
                if framed:
                    yield previous
                for n in range(1, (day - before).days):
                    yield before + timedelta(days=n), ticks.clear()
                framed = True
            previous = day, ticks


def digest(day_ticks: pl.DataFrame) -> str:
    """SHA-256 of the ticks as normalised text, whatever the export they come from."""
    line = pl.concat_str(
        pl.col("time").dt.strftime("%Y-%m-%dT%H:%M:%S%.3fZ"),
        *(pl.col(column).cast(pl.String) for column in COLUMNS[1:]),
        separator=";",
    )
    # Joined by polars rather than a Python loop: the same text, much faster.
    text = day_ticks.select(pl.concat_str(line, pl.lit("\n")).str.join("")).item()
    return hashlib.sha256((text or "").encode()).hexdigest()


def minute_bars(ticks: pl.DataFrame) -> pl.DataFrame:
    """M1 bars at mid price, labelled by their first minute; no bar without a tick."""
    return (
        ticks.with_columns(
            mid=(pl.col("ask") + pl.col("bid")).cast(MID) / 2,
            spread=(pl.col("ask") - pl.col("bid")).cast(pl.Float64),
        )
        .group_by_dynamic("time", every="1m")
        .agg(
            open=pl.col("mid").first(),
            high=pl.col("mid").max(),
            low=pl.col("mid").min(),
            close=pl.col("mid").last(),
            spread=pl.col("spread").mean(),
            ticks=pl.len(),
        )
    )


def daily_bars(minutes: pl.DataFrame) -> pl.DataFrame:
    """UTC daily bars from M1 bars; the spread is the mean over every tick."""
    return (
        minutes.group_by(day=pl.col("time").dt.date(), maintain_order=True)
        .agg(
            open=pl.col("open").first(),
            high=pl.col("high").max(),
            low=pl.col("low").min(),
            close=pl.col("close").last(),
            spread=(pl.col("spread") * pl.col("ticks")).sum() / pl.col("ticks").sum(),
            ticks=pl.col("ticks").sum(),
        )
        .sort("day")
    )


def sessions(minutes: pl.DataFrame) -> pl.DataFrame:
    """M1 bars in time order with their session and its first and last minute."""
    gap = pl.col("time").diff()
    absent = (pl.col("time").shift(1) + timedelta(minutes=1)).dt.time()
    edge = (gap > SESSION_GAP) & absent.is_between(PAUSE_FROM, PAUSE_TO, closed="left")
    return (
        minutes.sort("time")
        .with_columns(session=edge.fill_null(True).cum_sum())
        .with_columns(
            session_first=pl.col("time").min().over("session"),
            session_last=pl.col("time").max().over("session"),
        )
    )


def intraday_bars(minutes: pl.DataFrame, every: str) -> pl.DataFrame:
    """UTC windows of `every` cut at the session edges, with the spread of their
    first and last minute; a window holding a pause gives one bar on each side.
    """
    return (
        sessions(minutes)
        .group_by_dynamic("time", every=every, group_by="session", label="left")
        .agg(
            first=pl.col("time").first(),
            open=pl.col("open").first(),
            high=pl.col("high").max(),
            low=pl.col("low").min(),
            close=pl.col("close").last(),
            open_spread=pl.col("spread").first(),
            close_spread=pl.col("spread").last(),
            minutes=pl.len(),
            last_of_session=(pl.col("time") == pl.col("session_last")).any(),
            day=pl.col("session_last").first().dt.date(),
        )
        .sort("first")
    )


def _path(store: Path, scope: str, day: date) -> Path:
    return store / scope / f"{day:%Y}" / f"{day:%m}" / f"{day:%d}.parquet"


def _write(frame: pl.DataFrame, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    frame.write_parquet(partial)
    partial.replace(target)


def lock_of(store: Path) -> Path:
    """The lock of a store: local, like the days it pins."""
    return store / "ticks.lock"


def load_lock(lock: Path) -> dict[date, tuple[int, str]]:
    if not lock.exists():
        return {}
    pinned = {}
    for line in lock.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            day, count, fingerprint = line.split()
            pinned[date.fromisoformat(day)] = (int(count), fingerprint)
    return pinned


def save_lock(lock: Path, pinned: dict[date, tuple[int, str]]) -> None:
    lines = ["# UTC day, tick count, SHA-256 of the normalised ticks"]
    lines += [f"{day} {n} {sha}" for day, (n, sha) in sorted(pinned.items())]
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def import_exports(
    exports: Iterable[Path], store: Path, lock: Path
) -> dict[str, list[date]]:
    """Store the complete days of each export, checked against the lock.

    Each day gets its tick and M1 files; each year seen, its daily file rebuilt
    from the M1 files. An export is rejected whole: its days are staged, and
    stored only once the last line is read, then the export file is deleted. A
    pinned day is never rewritten: identical, it is skipped; divergent, the
    import stops with the store and the export left as they were.
    """
    pinned = load_lock(lock)
    report: dict[str, list[date]] = {"imported": [], "identical": []}
    staging = store / ".staging"
    for export in exports:
        shutil.rmtree(staging, ignore_errors=True)
        staged = {}
        try:
            for day, day_ticks in export_days(export):
                found = (day_ticks.height, digest(day_ticks))
                if day in pinned and pinned[day] != found:
                    raise DivergentDay(f"{export.name}: {day} differs from the lock")
                stored = _path(store, "ticks", day).exists() or not day_ticks.height
                if day in pinned and stored:
                    report["identical"].append(day)
                    continue
                if day_ticks.height:
                    _write(day_ticks, _path(staging, "ticks", day))
                    _write(minute_bars(day_ticks), _path(staging, "m1", day))
                staged[day] = found
            for day, found in staged.items():
                for scope in ("ticks", "m1") if found[0] else ():
                    target = _path(store, scope, day)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    _path(staging, scope, day).replace(target)
                pinned[day] = found
                report["imported"].append(day)
            save_lock(lock, pinned)
            export.unlink()  # its days are stored: the CSV only takes space
        finally:
            shutil.rmtree(staging, ignore_errors=True)
    for year in sorted({day.year for days in report.values() for day in days}):
        _write_daily(store, year, pinned)
    return report


def store_status(store: Path, lock: Path) -> dict[str, Any]:
    """What the store holds, from its lock: period, sessions, gaps and size."""
    pinned = load_lock(lock)
    if not pinned:
        return {"store": str(store), "days": 0}
    first, last = min(pinned), max(pinned)
    calendar = (first + timedelta(days=n) for n in range((last - first).days + 1))
    return {
        "store": str(store),
        "first_day": first,
        "last_day": last,
        "days": len(pinned),
        "sessions": sum(1 for n, _ in pinned.values() if n),
        "closed_days": sum(1 for n, _ in pinned.values() if not n),
        "missing_days": [day for day in calendar if day not in pinned],
        "ticks": sum(n for n, _ in pinned.values()),
        "size_bytes": sum(f.stat().st_size for f in store.rglob("*.parquet")),
    }


def verify_store(
    store: Path, lock: Path, start: date | None = None, end: date | None = None
) -> dict[date, str]:
    """Stored tick days that no longer match their lock line, with the reason."""

    def check(day: date, count: int, fingerprint: str) -> str | None:
        path = _path(store, "ticks", day)
        if not path.exists():
            return "missing"
        if (found := pl.read_parquet(path)).height != count:
            return f"{found.height} ticks, {count} pinned"
        return None if digest(found) == fingerprint else "fingerprint differs"

    days = [
        (day, count, fingerprint)
        for day, (count, fingerprint) in sorted(load_lock(lock).items())
        if count and not (start and day < start) and not (end and day > end)
    ]
    # Reading and hashing release the GIL: threads check several days at once.
    with ThreadPoolExecutor() as pool:
        reasons = list(pool.map(lambda args: check(*args), days))
    return {
        day: reason for (day, _, _), reason in zip(days, reasons, strict=True) if reason
    }


def _write_daily(store: Path, year: int, pinned: dict[date, tuple[int, str]]) -> None:
    days = sorted(day for day, (n, _) in pinned.items() if day.year == year and n)
    if days:
        minutes = pl.read_parquet([_path(store, "m1", day) for day in days])
        _write(daily_bars(minutes), store / "daily" / f"{year}.parquet")


# ///////////////////////////////////////////////////////////////
# BAR SOURCE ADAPTER
# ///////////////////////////////////////////////////////////////


@dataclass(frozen=True)
class JForexTicks:
    """The three scopes of the stored days; a day missing from the lock is an error."""

    store: Path
    lock: Path

    def _days(self, start: date, end: date) -> list[date]:
        if start > end:
            raise ValueError("The period starts after its end")
        pinned = load_lock(self.lock)
        days = [start + timedelta(days=n) for n in range((end - start).days + 1)]
        if missing := [day for day in days if day not in pinned]:
            raise ValueError(f"Days not imported, from {missing[0]} ({len(missing)})")
        return [day for day in days if pinned[day][0]]

    def _scan(self, scope: str, start: date, end: date) -> pl.DataFrame:
        paths = [_path(self.store, scope, day) for day in self._days(start, end)]
        return pl.read_parquet(paths) if paths else pl.DataFrame()

    def ticks(self, start: date, end: date) -> pl.DataFrame:
        return self._scan("ticks", start, end)

    def minutes(self, start: date, end: date) -> pl.DataFrame:
        return self._scan("m1", start, end)

    def daily(self, start: date, end: date) -> pl.DataFrame:
        days = self._days(start, end)
        if not days:
            return pl.DataFrame()
        years = range(days[0].year, days[-1].year + 1)
        daily = pl.read_parquet([self.store / "daily" / f"{y}.parquet" for y in years])
        return daily.filter(pl.col("day").is_between(start, end))

    def bars(self, start: date, end: date) -> list[Bar]:
        """Daily sessions at mid price, for the backtest; days without ticks are closed."""
        daily = self.daily(start, end)
        if daily.is_empty():
            return []
        return [
            Bar(day, open_, close)
            for day, open_, close in daily.select("day", "open", "close").iter_rows()
        ]

    def four_hour(
        self, start: date, end: date
    ) -> tuple[list[Bar], dict[date, tuple[Decimal, Decimal]]]:
        """Four-hour bars cut at the session edges, and the spread of the first and
        last minute of each one, keyed by its first minute, to 0.0001 USD.
        """
        minutes = self.minutes(start, end)
        if minutes.is_empty():
            return [], {}
        frame = intraday_bars(minutes, "4h")
        columns = ("day", "open", "close", "first", "last_of_session")
        bars: list[Bar] = [
            IntradayBar(*row) for row in frame.select(columns).iter_rows()
        ]
        spreads = {
            first: (Decimal(str(round(o, 4))), Decimal(str(round(c, 4))))
            for first, o, c in frame.select(
                "first", "open_spread", "close_spread"
            ).iter_rows()
        }
        return bars, spreads

    def spreads(self, start: date, end: date) -> dict[date, tuple[Decimal, Decimal]]:
        """Mean spread of the first and of the last minute of each session, where
        the open and the close fill, to 0.0001 USD.
        """
        minutes = self.minutes(start, end)
        if minutes.is_empty():
            return {}
        sessions = minutes.group_by(day=pl.col("time").dt.date(), maintain_order=True)
        return {
            day: (Decimal(str(round(first, 4))), Decimal(str(round(last, 4))))
            for day, first, last in sessions.agg(
                first=pl.col("spread").first(), last=pl.col("spread").last()
            ).iter_rows()
        }


@dataclass(frozen=True)
class FourHourBars:
    """Four-hour bars of a period, loaded once, with their measured spreads.

    A bar belongs to the date of its session: one that opens on the evening
    before a period starts belongs to it, so the load reaches a week beyond the
    period on each side, within the store.
    """

    loaded: list[Bar]
    spreads: dict[date, tuple[Decimal, Decimal]]

    @classmethod
    def load(cls, ticks: JForexTicks, start: date, end: date) -> "FourHourBars":
        pinned = load_lock(ticks.lock)
        margin = timedelta(days=7)
        first, last = max(min(pinned), start - margin), min(max(pinned), end + margin)
        bars, spreads = ticks.four_hour(first, last)
        return cls([bar for bar in bars if start <= bar.day <= end], spreads)

    def bars(self, start: date, end: date) -> list[Bar]:
        return [bar for bar in self.loaded if start <= bar.day <= end]


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = [
    "HEADER",
    "DivergentDay",
    "FourHourBars",
    "JForexTicks",
    "daily_bars",
    "digest",
    "export_days",
    "import_exports",
    "intraday_bars",
    "lock_of",
    "minute_bars",
    "sessions",
    "store_status",
    "verify_store",
]
