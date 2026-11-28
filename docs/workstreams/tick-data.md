# Tick, minute and daily data

Previous in the foundations · [Mean reversion on XAU/USD](mean-reversion.md)

The framework now holds XAU/USD at three scopes: tick, one minute (M1) and daily. Ticks are the single source; the M1 and daily bars derive from them, so the three scopes agree by construction. Experiments and future models read the same prices whatever their scope.

## Source and licence

The ticks are Dukascopy quotes, exported by hand from the JForex 4 platform with a demo account. The terms of use of dukascopy.com allow downloads for personal, non-commercial use. They forbid scrapers, robots and data mining without written consent, and using the site "to construct a database of any kind". The framework therefore never accesses Dukascopy: it only imports the exports made in JForex. The exports and the store stay out of the repository, in `.tmp/`; only the lock that pins them is versioned.

The 8 archived experiments keep their Touhid-HZ and EV Trading Labs daily sources, so that their archives still replay.

## Export

In JForex 4, Tools > Historical Data Manager:

| Setting | Value |
| --- | --- |
| Platform time zone | UTC |
| Instrument, period | XAU/USD, Ticks |
| Separators | Decimal point, `;` between columns |
| Range | One month, with one day of margin on each side, ending at 00:00 |

The export header must read `Time (UTC);Ask;Bid;AskVolume;BidVolume`. A range ending at 23:59 leaves out the last minute of the day: on 2 January 2024, it dropped 20 ticks and the close. The files go into `.tmp/jforex/`, then `uv run poe ticks` imports them.

## Import

`trading_framework.infrastructure.data.jforex` reads each export strictly. A wrong header, a line with a decimal comma, a missing field or more decimals than expected, ticks out of order or an ask below the bid reject the whole file. Polars would otherwise truncate extra decimals silently.

Only the UTC days an export fully covers are imported: a tick before the day and one from the next day on prove it. The import thus depends neither on the file name nor on the range typed in JForex. A day without ticks inside an export, such as a Saturday, is pinned as closed.

Each imported day is pinned in `data/XAUUSD-ticks.lock` by its tick count and the SHA-256 of its ticks as normalised text. The fingerprint depends neither on how the exports are cut nor on their line endings. A day already pinned is never rewritten: identical, it is skipped; divergent, the import stops and the stored files stay unchanged.

The store keeps one Parquet file per day and scope in `.tmp/ticks/XAUUSD/`: about 0.7 MB of ticks and 35 KB of M1 bars per day, against 8 MB of CSV.

## Scopes

`JForexTicks` reads the three scopes over a period, and fails when a day of the period is missing from the lock:

| Scope | Method | Content |
| --- | --- | --- |
| Tick | `ticks` | UTC time to the millisecond, ask, bid, ask and bid volumes |
| M1 | `minutes` | Mid-price open, high, low and close, mean spread and tick count |
| Daily | `bars` | `Bar` sessions for the backtest, as a `BarSource` |

Prices stay exact decimals: a mid price has four decimals, half of the sum of two three-decimal prices. Bars are labelled by the start of their period, in UTC. A minute without ticks has no bar, and a day without ticks no session.

## Checks

Fabricated exports cover the strict reading, the complete-day rule, the lock, divergent days and the M1 and daily aggregation, without data.

On the imported days, the daily bars derived from the ticks reproduce the Touhid-HZ candles. Both derive from Dukascopy quotes, so the integration test requires the same calendar, the same tick count and opens and closes within 0.001 USD, the rounding of Touhid-HZ:

| Day | Ticks | Open | Close | Mean spread | Touhid-HZ ticks, open, close, spread |
| --- | ---: | ---: | ---: | ---: | --- |
| 2 January 2024 | 137,108 | 2,063.8105 | 2,059.6300 | 0.3246 | 137,108, 2,063.811, 2,059.63, 0.3246 |
| 3 January 2024 | 161,554 | 2,059.6450 | 2,043.0450 | 0.3280 | 161,554, 2,059.645, 2,043.045, 0.328 |

The test widens with each import. The EV Trading Labs check of 2019 to 2023 will get its tolerance once its rounding is observed on imported days.
