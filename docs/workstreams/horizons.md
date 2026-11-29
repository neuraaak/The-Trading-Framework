# Horizons

Previous in the foundations · [Risk manager](risk-manager.md)

Every workstream so far decides once a day, at the open of a UTC daily bar. The [scope](../product/scope.md#horizons) lists day trading as planned, since the minute bars of the tick store make it possible. This workstream closes the last open item of [phase 1](../product/roadmap.md#phase-1-foundations): it confirms which horizons the following phases study. The candidates, the measures and the decision rule below were fixed on 29 November 2026, before any measure was computed.

## Scope

The decision covers the current scope of the [product](../product/scope.md): the gold CFD at IG's conditions, long positions only, without leverage, one ounce at most, 5,000 USD of capital. It is reopened if the instrument, short selling or leverage change.

Decided in advance: **no strategy is run in this workstream.** A horizon is judged on its cost structure and on the quality of its data, never on the returns of a strategy replayed on it. Choosing the horizon from returns would select on the outcome, and the following workstreams would inherit that choice as an untested parameter.

## Candidates

| #   | Horizon         | Bars                                        | Carry                                        |
| --- | --------------- | ------------------------------------------- | -------------------------------------------- |
| D1  | Daily           | UTC daily bars, the current horizon         | One night per bar                            |
| H4  | Four hours      | UTC bars starting at 00:00, 04:00, …, 20:00 | None: the position is closed before rollover |
| H1  | One hour        | UTC bars starting on each hour              | None: the position is closed before rollover |
| M15 | Fifteen minutes | UTC bars starting at :00, :15, :30 and :45  | None: the position is closed before rollover |

Every bar is built from the M1 bars of the tick store at mid price, as `daily_bars` does for D1: a bar without a tick does not exist. Scalping, below fifteen minutes, stays out of scope.

The three intraday candidates are studied as day trading: a strategy on them holds no position over the nightly rollover, so it pays no carry. A strategy that does hold overnight is a swing strategy with finer timing, and it carries the costs of D1 on top of its own.

## Measures

Each measure is computed for each candidate and each year from 2020 to 2025, on every bar of the year.

| Measure         | Definition                                                                                                                  |
| --------------- | --------------------------------------------------------------------------------------------------------------------------- |
| Opening spread  | Median of the spread of the first M1 bar of each bar, since orders fill at the bar open                                     |
| Round-trip cost | Opening spread + 2 × 0.10 USD slippage + carry of one bar: 6.92 % / 365 of the year's median close for D1, 0 for the others |
| Typical move    | Median true range of one bar: the largest of high − low and the distances of high and low to the previous close             |
| Cost ratio      | Round-trip cost / typical move                                                                                              |
| Coverage        | Share of the bars that hold at least half of their minutes, among the bars that lie inside a session                        |

The round-trip cost counts half a spread at the entry and half at the exit, which the median opening spread approximates as one spread. It is the cost of a position held for a single bar, the shortest trade the horizon allows: a longer trade spreads the same cost over a larger move.

A session ends on a gap of more than 30 minutes between two M1 bars that starts between 20:30 and 23:00 UTC: the daily break and the weekend. A bar lies inside a session when one session covers it from its first minute to its last. The bars at the edges, such as the one-hour reopening on Sunday evening, are partial by construction and stay out of the coverage; a gap of the data elsewhere still counts. Every D1 bar holds a break or a weekend edge, so its coverage is undefined, which rule 1 makes irrelevant.

Amended on 29 November 2026, before any measure was computed: the first definition of coverage counted every bar that holds a tick, so the Sunday reopening failed K2 every winter week, from the structure of the market rather than from the data.

## Criteria

A candidate is retained only if it meets both criteria in every year.

| #   | Criterion | Met when          |
| --- | --------- | ----------------- |
| K1  | Cost      | Cost ratio ≤ 10 % |
| K2  | Data      | Coverage ≥ 98 %   |

K1 holds in every year, not on average, for the same reason as [S4](walk-forward.md#acceptance-thresholds): a horizon whose costs eat the move in one fold would fail there whatever the strategy. K2 keeps the horizon replayable on the data the framework holds; the gaps of the JForex exports weigh more on short bars.

## Decision rule

1. D1 stays the horizon of the references, the 20 moving average and mean reversion, whatever the verdict: their archived campaigns are not replayed.
2. Among the intraday candidates that meet K1 and K2, the shortest one is confirmed as the day-trading horizon of the following phases. K1 already bounds the costs, so the shorter horizon is kept for the larger number of decisions it gives each fold.
3. When no intraday candidate meets K1 and K2, day trading leaves the planned horizons of the scope, and the workstream records which criterion each candidate missed in which year.

Decided in advance: a confirmed intraday horizon opens, in the roadmap, the engine work it needs (intraday bars in the replay, the daily loss limit of the [risk manager](risk-manager.md)) before any intraday strategy is studied. Its strategies are judged later with the thresholds S1 to S8, on the same yearly folds.

## Reproduction

`experiments/horizons.py` reads the tick store, builds the bars of each candidate from the M1 bars, prints the measures, the criteria and the decision. Its entry in `experiments/experiments.toml` is added before the run.

## Results

**Decision: H4 is the day-trading horizon of the following phases, by rule 2; D1 stays the horizon of the references.** H4 meets K1 and K2 in every year. H1 fails K1 from 2020 to 2024 and M15 fails it in every year. Full output: [horizons.json](horizons.json).

Cost ratio, round-trip cost over the median true range of one bar:

| Year | D1    | H4    | H1         | M15        |
| ---- | ----- | ----- | ---------- | ---------- |
| 2020 | 4.5 % | 6.7 % | **13.1 %** | **26.3 %** |
| 2021 | 4.9 % | 7.9 % | **15.9 %** | **32.2 %** |
| 2022 | 4.7 % | 7.5 % | **14.7 %** | **30.1 %** |
| 2023 | 4.8 % | 8.1 % | **16.0 %** | **32.2 %** |
| 2024 | 4.0 % | 5.8 % | **12.0 %** | **24.3 %** |
| 2025 | 3.3 % | 4.3 % | 8.6 %      | **17.8 %** |

In bold, the years that fail K1. The coverage of the intraday candidates lies between 99.3 % and 100 % every year, well above K2.

## Reading

- **The spread does not shrink with the bar.** The median opening spread stays between 0.33 and 0.65 USD on every horizon, so the round-trip cost is almost fixed while the move shrinks with the square root of time, roughly. From H4 to H1 the move falls by about half and the ratio doubles.
- **H4 passes with a margin of two points at worst.** Its ratio reaches 8.1 % in 2023, the calmest year. A single-bar trade on H4 still gives up about 8 % of the typical move to costs; the strategies of the following phases have to hold longer or capture more than that.
- **2025 is the exception, not the rule.** Its volatility, a median daily range of 45 USD against about 20 before, brings H1 under the threshold for that year alone. K1 asks every year, so H1 stays out.
- **D1 coverage is reported but not used.** About ten D1 bars a year lie inside a session: holiday sessions whose early close falls outside the 20:30–23:00 window, so their coverage is not meaningful. Rule 1 keeps D1 whatever its criteria.
