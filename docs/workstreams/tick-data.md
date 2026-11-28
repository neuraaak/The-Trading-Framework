# Tick, minute and daily data

Previous in the foundations · [Mean reversion on XAU/USD](mean-reversion.md)

The framework now holds XAU/USD at three scopes: tick, one minute (M1) and daily. Ticks are the single source; the M1 and daily bars derive from them, so the three scopes agree by construction. Experiments and future models read the same prices whatever their scope.

## Source and licence

The ticks are Dukascopy quotes, exported by hand from the JForex 4 platform with a demo account. The terms of use of dukascopy.com allow downloads for personal, non-commercial use. They forbid scrapers, robots and data mining without written consent, and using the site "to construct a database of any kind". The framework therefore never accesses Dukascopy: it only imports the exports made in JForex. The exports and the store stay on the user's machine, in `~/.the-trading-framework/`, and nothing of them is versioned. Each user exports the data under their own account: [Get the XAU/USD tick data from JForex](../guides/jforex-tick-data.md).

The 8 archived experiments keep their Touhid-HZ and EV Trading Labs daily sources, so that their archives still replay.

## Export

In JForex 4, Tools > Historical Data Manager:

| Setting            | Value                                                                          |
| ------------------ | ------------------------------------------------------------------------------ |
| Platform time zone | UTC                                                                            |
| Instrument, period | XAU/USD, Ticks                                                                 |
| Separators         | Decimal point, `;` between columns                                             |
| Range              | One month to one year, with three days of margin on each side, ending at 00:00 |

The export header must read `Time (UTC);Ask;Bid;AskVolume;BidVolume`. A range ending at 23:59 leaves out the last minute of the day: on 2 January 2024, it dropped 20 ticks and the close. The files go into `~/.the-trading-framework/jforex/`, then `uv run ttf data import jforex` imports them.

## Import

`trading_framework.infrastructure.data.jforex` reads each export strictly, one UTC day at a time, so a whole year never sits in memory. The days are staged, then stored only once the last line has been read, and the export is deleted. A wrong header, a line with a decimal comma, a missing field or more decimals than expected, ticks out of order or an ask below the bid reject the whole file. Polars would otherwise truncate extra decimals silently.

Only the UTC days an export fully covers are imported: a tick before the day and one from the next day on prove it. The import thus depends neither on the file name nor on the range typed in JForex. A day without ticks inside an export, such as a Saturday, is pinned as closed.

Each imported day is pinned in the store's `ticks.lock` by its tick count and the SHA-256 of its ticks as normalised text. The fingerprint depends neither on how the exports are cut nor on their line endings. A day already pinned is never rewritten: identical, it is skipped; divergent, the import stops and the stored files stay unchanged.

The lock is local, like the days it describes: in the repository, it would list days a user has not imported, and each import would modify a versioned file. An experiment that reads the ticks will pin the days it uses in its own manifest, and the replay test will check them.

The store keeps one Parquet file per day for ticks and M1 bars, and one per year for daily bars, in `~/.the-trading-framework/XAUUSD/`: about 1 MB of ticks and 30 KB of M1 bars per session of 2025, against 13 MB of CSV. The `TTF_DATA_HOME` variable moves the whole folder.

## Scopes

`JForexTicks` reads the three scopes over a period, and fails when a day of the period is missing from the lock:

| Scope | Method          | Content                                                                                  |
| ----- | --------------- | ---------------------------------------------------------------------------------------- |
| Tick  | `ticks`         | UTC time to the millisecond, ask, bid, ask and bid volumes                               |
| M1    | `minutes`       | Mid-price open, high, low and close, mean spread and tick count                          |
| Daily | `daily`, `bars` | Daily bars with spread and tick count; `Bar` sessions for the backtest, as a `BarSource` |

Prices stay exact decimals: a mid price has four decimals, half of the sum of two three-decimal prices. Bars are labelled by the start of their period, in UTC. A minute without ticks has no bar, and a day without ticks no session.

## Checks

Fabricated exports cover the strict reading, the complete-day rule, the lock, divergent days and the M1 and daily aggregation, without data.

On the imported days, the daily bars derived from the ticks reproduce the Touhid-HZ candles. Both derive from Dukascopy quotes, so the integration test requires the same calendar, the same tick count and opens and closes within 0.001 USD, the rounding of Touhid-HZ.

The year 2025 was imported from a single export, from 29 December 2024 to 4 January 2026, in two minutes. It holds 71,403,972 ticks over 312 sessions; the other 53 days are closed. Against the 312 Touhid-HZ candles of 2025:

| Check                  | Result                                                                |
| ---------------------- | --------------------------------------------------------------------- |
| Calendar               | Same 312 sessions                                                     |
| Tick count             | Equal on every session                                                |
| Open, high, low, close | At most 0.0005 USD apart: the rounding of Touhid-HZ to three decimals |
| Mean spread            | At most 0.00005 USD apart: the rounding of Touhid-HZ to four decimals |

On 2 January 2024, the first day imported, the ticks give 137,108 ticks, an open of 2,063.8105, a close of 2,059.6300 and a mean spread of 0.3246, against 137,108, 2,063.811, 2,059.63 and 0.3246 for Touhid-HZ.

The store now covers 2020 to 2025, one yearly export each, from 30 December 2019 to 1 January 2026 without a gap. The framework goes no further back: five full years and the current one.

| Year | Sessions | Ticks      | Tick files |
| ---- | -------- | ---------- | ---------- |
| 2020 | 312      | 55,827,170 | 239 MB     |
| 2021 | 310      | 53,099,638 | 226 MB     |
| 2022 | 310      | 53,851,664 | 236 MB     |
| 2023 | 309      | 36,428,829 | 158 MB     |
| 2024 | 313      | 56,217,145 | 248 MB     |
| 2025 | 312      | 71,403,972 | 328 MB     |

The integration test checks 2024 and 2025 against Touhid-HZ. For 2020 to 2023, a one-off comparison with the EV Trading Labs candles gives the same calendar, and opens and closes within 0.005 USD: EV rounds bid and ask to two decimals. Their highs and lows differ by up to 0.73 USD, since EV averages the bid and ask highs, which is not the high of the mid price. The backtest only reads opens and closes.
