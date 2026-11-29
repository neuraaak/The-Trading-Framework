# Intraday replay

Previous in the foundations · [Horizons](horizons.md)

The [horizons decision](horizons.md) confirmed four-hour bars as the day-trading horizon, and decided that the engine work they need comes before any intraday strategy. Until this workstream, the replay only reads UTC daily bars: one decision a day, carry charged between two days, the risk limits checked once a day. This workstream extends the replay to four-hour bars, adds the daily loss limit planned in the [risk policy](../product/risk.md), and closes the last open item of [phase 1](../product/roadmap.md#phase-1-foundations). The requirements and the acceptance checks below were fixed on 29 November 2026, before any code was written.

Decided in advance: **no strategy is studied on four-hour bars in this workstream.** The checks replay buy-and-hold and hand-computable cases only. The first intraday strategy gets its own protocol, with the thresholds S1 to S8.

## Sessions

The market of XAU/USD pauses every day for about an hour around 22:00 UTC and closes for the weekend. A session runs from one pause to the next. Its edges follow the definition of the [horizons decision](horizons.md#measures): a gap of more than 30 minutes between two M1 bars that starts between 20:30 and 23:00 UTC. The CFD rollover, which charges the carry, falls on that pause.

The session definition moves from the archived script into the package, so that the replay, the risk limits and later workstreams share it. The archived script stays unchanged.

## Bars

| Requirement   | Rule                                                                                                                               |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| Windows       | UTC windows starting at 00:00, 04:00, …, 20:00, built from the M1 bars of the tick store at mid price, as in the horizons decision |
| Session edges | A window that holds a session edge is cut at the edge into two bars, so that no bar spans the pause or the weekend                 |
| Time          | Each bar carries the time of its first and of its last minute; a window without a tick gives no bar                                |
| Daily bars    | Unchanged: UTC days, their journal keeps its `date` key, and every archive replays as before                                       |

Cutting the windows at the edges keeps the rollover between two bars: a position can be closed before it, and the carry is charged at a known point. The window starting at 20:00 holds the pause from Monday to Thursday, so about one bar in eight is cut in two. The cost ratio measured in the horizons decision counted those windows whole; the decision is not reopened, since a strategy's costs depend on how long it holds, not on the length of one bar.

## Costs

| Cost     | Rule                                                                                                                                                                      |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Spread   | The measured spread of the fill minute: the first M1 bar of the bar at the open, its last M1 bar at the close, as on daily bars                                           |
| Slippage | 0.10 USD an ounce per execution, unchanged                                                                                                                                |
| Carry    | Charged when a position is held from the last bar of a session to the first bar of the next one, for the calendar days between the dates of those two sessions' last bars |

On daily bars, carry counts the calendar days between two UTC days. The session rule gives the same seven nights a week: one between each pair of weekday sessions, and three from the Friday session to the one that reopens on Sunday evening and ends on Monday.

## Risk limits

The existing limits keep their rules and act on four-hour bars as they do on daily bars: a breach seen at a close acts at the next open. Two rules are added, both off by default.

| Limit            | Breached when                                                                                             | Effect                                                                       |
| ---------------- | --------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| Daily loss limit | An account value at a close at or below the value at the last close of the previous session × (1 − limit) | Exit at the next open, then no entry until the first bar of the next session |
| Flat overnight   | The last bar of a session, whatever the position                                                          | Exit at the close of that bar; entries resume at the next session            |

The flat-overnight rule makes the assumption of the horizons decision checkable: a day-trading strategy pays no carry because it holds nothing at the rollover. It exits at the close, not at the next open, since the next open is already past the rollover.

## Performance

Returns, drawdowns and ratios are read on the account value at the last close of each session, on both horizons. A strategy on four-hour bars and its references are then observed at the same points, so the drawdown comparison of S4 stays fair: the maximum drawdown [depends on the observation frequency](../trading/risk-and-performance.md). The drawdown over every four-hour close is reported beside it, without entering any criterion. Sharpe and Sortino take the number of session closes of the year as their periods.

## Command line

`ttf backtest` takes `--horizon d1|h4`, `d1` by default, and `--max-daily-loss` and `--flat-overnight` for the new limits. `ttf walk-forward` does not take a horizon yet: it comes with the first intraday strategy and its protocol.

## Acceptance checks

The workstream is delivered only if every check passes.

| #   | Check            | Passes when                                                                                                                                                          |
| --- | ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| R1  | Non-regression   | `poe experiments` leaves every archive unchanged, and the replay tests pass                                                                                          |
| R2  | Bars             | Merging the two parts of each cut bar gives back, every year from 2020 to 2025, the bar counts of [horizons.json](horizons.json) and the bars built from the M1 bars |
| R3  | Buy-and-hold     | One ounce bought at the first open of 2020 and sold at the last close of 2025 gives the same prices and spread costs on both horizons, to the cent                   |
| R4  | Carry            | That buy-and-hold pays the same number of nights on both horizons, and a total carry within 1 % of the daily one; the gap comes from the price at the rollover       |
| R5  | Flat overnight   | With the rule on, the position is zero at every session close and no carry is charged, over 2020–2025 and on hand-computable cases                                   |
| R6  | Daily loss limit | Hand-computable cases: a breach exits at the next open and blocks entries until the next session; a value just above the limit keeps the position; off by default    |
| R7  | Determinism      | Two four-hour replays of 2020–2025 give identical journals                                                                                                           |

R3 holds exactly because a daily bar and the first and last four-hour bars of the period open and close on the same minutes.

## Out of scope

- Strategies on four-hour bars, and a walk-forward on them.
- Hourly and 15-minute bars, rejected by the horizons decision.
- Stops held by a broker during a bar, which come with the connectors of [phase 5](../product/roadmap.md#phase-5-broker-integration).

## Results

**Every check passes.** Full output: [intraday-replay.json](intraday-replay.json), replayed by `experiments/intraday_replay.py`; R1 and R6 are checked by `poe experiments` and the tests.

| #   | Check            | Result                                                                                                                        |
| --- | ---------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| R1  | Non-regression   | Every archive replays unchanged                                                                                               |
| R2  | Bars             | 10,794 bars from 9,600 windows: 1,194 cut at a session edge; merged, they give back the 1,593 to 1,606 windows a year of 1.11 |
| R3  | Buy-and-hold     | Bought at 1,518.68855 and sold at 4,318.5041 USD on both horizons                                                             |
| R4  | Carry            | 2,190 nights on both; 909.98 USD on daily bars against 909.72 USD on four-hour bars, a gap of 0.03 %                          |
| R5  | Flat overnight   | No position at any of the 1,500 session closes, no carry                                                                      |
| R6  | Daily loss limit | The control cases of `tests/test_intraday.py` pass                                                                            |
| R7  | Determinism      | Two replays give the same journal                                                                                             |

## Design

`IntradayBar` of `trading_framework.domain.market` extends `Bar` with `time`, the first minute of the bar, and `last_of_session`; a daily bar answers `None` and `True`. Its tuple keeps the three fields of a daily bar, so the archived scripts, which serialise bars, give the same output: a first version that added the fields to `Bar` itself changed the walk-forward archive, and R1 caught it. The last minute of a bar, named in the requirements, was left out: nothing reads it.

`sessions` and `intraday_bars` of `trading_framework.infrastructure.data.jforex` hold the session definition, and `JForexTicks.four_hour` gives the bars and their spreads. The replay charges carry after the last bar of a session only, which is every bar on daily data, and an intraday journal line carries `time` and `session_close`. `session_closes` of the metrics feeds the returns, the ratios and the drawdown; `max_drawdown_bars_pct` appears for intraday journals only.

Three points found on the way:

- **A forced exit was not counted as a trade.** Since 1.10, the journal keeps the strategy's target, so a stop-loss or a drawdown exit left the round trips and the costs of `ttf backtest` one sale short. The metrics now read the position after the open as 0 when a risk limit overrides the target. No archive uses a limit, so none changes.
- **The daily loss limit does nothing on daily bars.** Each daily bar ends its own session, so a breach is cleared at the close that sees it, as the rule implies.
- **`days_in_position` counts bars.** On four-hour bars it counts the bars held, not days; its name is kept for the daily archives.
