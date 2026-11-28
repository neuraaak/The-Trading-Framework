# Get the XAU/USD tick data from JForex

The framework does not distribute market data: their licence forbids it. Each user exports the ticks from Dukascopy's JForex platform, under their own free account, then imports them into a local data folder.

The Dukascopy terms of use allow downloads for personal, non-commercial use, and forbid redistribution and automated access. Keep the exports and the imported data for yourself, and do not script downloads from Dukascopy.

## 1. Open a demo account and install JForex

1. Create a free demo account on the Dukascopy site.
2. Install **JForex 4 desktop**. The web platform has no export tool.
3. Log in to JForex with the demo account.
4. Set the platform clock to **UTC**: the time zone selector sits next to the clock, at the top right.

## 2. Export the ticks

Open **Tools > Historical Data Manager**, then set:

| Setting    | Value                                         |
| ---------- | --------------------------------------------- |
| Instrument | XAU/USD                                       |
| Period     | Ticks                                         |
| Start      | Three days before the first day wanted, 00:00 |
| End        | Three days after the last day wanted, 00:00   |
| Format     | CSV, decimal point, `;` between columns       |
| Folder     | `~/.the-trading-framework/jforex/`            |

An export can cover a single month or a whole year. For the year 2025, export from 29 December 2024 00:00 to 4 January 2026 00:00.

The import only keeps the days an export frames, with a tick before the day and one after it. The market closes from Friday 22:00 to Sunday 23:00 UTC: a month ending on a Friday needs the ticks of the following Sunday evening to prove its last day. Three days of margin on each side cover a weekend; around Easter or the year end, take a week. The extra days are imported too, which does no harm. Two exports cut exactly at the month boundary lose the days around it.

JForex proposes 02:00 to 01:59 by default: always type 00:00, since a range ending at 23:59 leaves out the last minute of the day.

The first line of the file must read:

```text
Time (UTC);Ask;Bid;AskVolume;BidVolume
```

Another time zone in the header, or decimal commas in the prices, will be rejected. If JForex writes decimal commas, set the decimal symbol of Windows to a point (Settings > Time and language > Regional format), then restart JForex.

A month weighs about 340 MB of CSV in 2025, a year about 4 GB. The import reads the export one day at a time, so a whole year never sits in memory: it takes about 15 seconds per month of ticks.

## 3. Import

From the repository root:

```shell
uv run ttf data import jforex
```

The import reads every export of `~/.the-trading-framework/jforex/` and prints the days it imported, and those already present and identical. It stores the days in `~/.the-trading-framework/XAUUSD/`:

| Folder                     | Content                                                 |
| -------------------------- | ------------------------------------------------------- |
| `ticks/YYYY/MM/DD.parquet` | Every tick of the UTC day                               |
| `m1/YYYY/MM/DD.parquet`    | One-minute bars at mid price                            |
| `daily/YYYY.parquet`       | Daily bars of the year                                  |
| `ticks.lock`               | Imported days, each with its tick count and fingerprint |

Once an export is stored, the import deletes its CSV file: the Parquet files and the lock are enough. An export it refuses stays in place.

To store the data elsewhere, on another disk for example, set the `TTF_DATA_HOME` variable to the folder to use, before the import and before each run.

## When the import refuses an export

| Message                   | Cause                                                                                                                   |
| ------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| `header …, expected …`    | Time zone other than UTC, or other separators: export again with the settings above                                     |
| `malformed line N`        | Decimal comma, missing field or unexpected decimals at line N                                                           |
| `… differs from the lock` | This day differs from the one already imported. Nothing was overwritten: check the export settings, then report the day |

A day the import skips is not an error: an export only proves the days strictly inside its range.
