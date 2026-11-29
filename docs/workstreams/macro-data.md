# Macroeconomic data

Previous in the research · [Hidden Markov regimes](hmm-regimes.md)

Every result so far reads XAU/USD prices alone. The [scope](../product/scope.md#data) plans the dollar trend and real interest rates as the first data beyond price: gold is priced in dollars, and a real rate is the opportunity cost of holding an asset that pays nothing. This workstream opens the item "data beyond price" of [phase 2](../product/roadmap.md#phase-2-quantitative-research): it brings both series into the framework, aligned so that a decision only reads what was published before it. The sources, the alignment rule and the checks below were fixed on 29 November 2026, before any series was downloaded.

**Status: beta, global context only.** Decided on 29 November 2026, after the checks: the access to macroeconomic data is complex enough that both series stay in beta. They are collected and aligned, and no model reads them for now.

Decided in advance: **no strategy or model reads these series in this workstream.** It delivers the data and its alignment only. The first model that uses them gets its own protocol, with the thresholds S1 to S8, so that the choice of the data is never tuned on a backtest.

## Sources

| #   | Series            | Source                                                                                                     | Frequency and publication                                     | Licence                                 |
| --- | ----------------- | ---------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------- | --------------------------------------- |
| M1  | 10-year real rate | `DFII10` on FRED: yield of the 10-year inflation-indexed Treasury, from the Federal Reserve's H.15 release | US business days; each day published by the next business day | US public domain, FRED cited            |
| M2  | Dollar trend      | Euro foreign exchange reference rate of the ECB, USD per EUR (`EXR.D.USD.EUR.SP00.A`)                      | TARGET business days; published the same day around 16:00 CET | Free reuse with the ECB cited as source |

The DXY index belongs to ICE and is not freely available. The euro is its largest component, 57.6 % of its weights, and the ECB rate is published daily without delay, so it stands for the dollar trend here. Two other candidates were set aside:

- The Federal Reserve's broad dollar index, `DTWEXBGS`, is published once a week: a decision could only read a value up to a week old.
- EUR/USD ticks from JForex would need another manual export of several years, for a daily variable that the ECB gives directly.

A rising EUR/USD is a falling dollar. The series keep their published sign; a model reading them chooses its own transformation.

## Collection

Both series join the declared sources of `sources.toml` and are collected by `poe data` into the `macro/` subfolder of the data folder, like the candle sources: a fixed URL over 2019–2025, kept only if its SHA-256 fingerprint matches the pinned one. A revision by the publisher changes the fingerprint and fails the collection, rather than changing the data of an archived experiment silently. The framework still ships no data: each user collects the series from their publisher.

## Alignment

| Rule         | Definition                                                                                                        |
| ------------ | ----------------------------------------------------------------------------------------------------------------- |
| Availability | M1 dated d can be read from 00:00 UTC on the second US business day after d; M2 dated d from 00:00 UTC on d + 1   |
| As of        | A session reads, for each series, the latest observation available at its first minute                            |
| Holidays     | A day without an observation, such as a US or TARGET holiday, has no value: the previous observation stays in use |
| Age          | Each value read carries its age, in calendar days between its date and the session                                |

The US business days are the weekdays on which M1 has a value, and every weekday after its last date. H.15 posts the yields of a business day in the afternoon of the next one, New York time, so M1 dated on a Friday is read from Tuesday, after Monday's posting. The ECB rate is published in the afternoon, Frankfurt time, so M2 dated d is known before midnight UTC. The same rule applies to four-hour bars: a bar reads what is available at its first minute.

## Acceptance checks

The workstream is delivered only if every check passes.

| #   | Check          | Passes when                                                                                                                                                                 |
| --- | -------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| C1  | Fingerprints   | Both files match their pinned SHA-256, and a modified copy is refused                                                                                                       |
| C2  | Content        | Dates are unique and increasing, every value is a number in a plausible range, -3 % to 5 % for M1 and 0.8 to 1.6 USD for M2, and missing days are only weekends or holidays |
| C3  | Point in time  | Hand-computable cases: a session never reads an observation before its availability, and a holiday keeps the previous value                                                 |
| C4  | Coverage       | Every daily session from 2020 to 2025 has a value of both series, at most 6 calendar days old                                                                               |
| C5  | Non-regression | `poe experiments` leaves every archive unchanged                                                                                                                            |

C4 allows 6 days for the year-end and Easter holidays, when the US and TARGET calendars close together over a weekend. The ages measured are reported per year.

## Out of scope

- A model or strategy reading the series, which comes with its own protocol.
- Inflation, monetary policy decisions and the VIX, other items of the [scope](../product/scope.md#data).
- A command of `ttf` for these series: `poe data` collects them, as it does the candles.

## Results

**Every check passes.** Full output: [macro-data.json](macro-data.json), replayed by `experiments/macro_data.py`; C3 is checked by `tests/test_macro.py`.

| #   | Check          | Result                                                                                                                                                                           |
| --- | -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| C1  | Fingerprints   | Both files match their pin; a copy with one byte changed is refused                                                                                                              |
| C2  | Content        | M1 from −1.19 % to 2.52 %, with 10 to 12 days a year without a value, all US bond market holidays; M2 from 0.9565 to 1.2338 USD, its 34 missing weekdays all TARGET closing days |
| C3  | Point in time  | The control cases pass                                                                                                                                                           |
| C4  | Coverage       | All 1,866 daily sessions read both series; the oldest value is 5 days old for each                                                                                               |
| C5  | Non-regression | Every archive replays unchanged                                                                                                                                                  |

A daily session usually reads M1 two or four days old, depending on the weekday, and M2 one to three days old. The oldest values fall on the first session of 2020 for M1, which reads 27 December 2019, and on the Tuesday after Easter 2020 for M2, which reads the Thursday before.

## Reading

- **The schedule of H.15 was checked, not its content.** The Federal Reserve posts H.15 at 4:15 p.m., New York time, on business days. Whether a posting holds the yields of that day or of the previous one is not stated on the pages read; the rule of two business days is conservative in both cases.
- **The coded form of C2 was corrected after its first run.** It first bounded the days without a value of M1 to the 11 federal holidays and listed the weekdays from 1 January 2019. Both were wrong for reasons unrelated to the data: the bond market also closes on Good Friday, and the file starts on 2 January 2019, after a holiday. The check now compares those days with a calendar of US bond market holidays, the federal holidays moved off weekends and Good Friday, Juneteenth from 2022. Every day without a value is in it; four days of the calendar have one, two Good Fridays and two holidays moved to a Friday, when the market opened.
- **The series live in a subfolder.** A first collection into the top data folder changed the walk-forward archive, which records the fingerprint of every file of that folder; C5 caught it.
