# PAPER mode

First in the broker integration · after [Intraday strategies](intraday-strategies.md)

**Status: protocol proposed for delivery [5.1], awaiting validation. No code is written before it is validated.**

The PAPER mode runs the strategy and the risk manager on real-time data, with orders filled on a fictitious portfolio ([execution modes](../product/execution.md#modes)). It is the first step of [phase 5](../product/roadmap.md#phase-5-broker-integration). This page fixes, before any connection to a feed, what the mode must do, which feed it reads, and the checks it must pass.

## What this workstream judges

No strategy is a candidate for paper trading: every family judged so far was rejected, on daily bars by the [walk-forward](walk-forward.md) and the [robustness tests](robustness.md), on four-hour bars by the [intraday study](intraday-strategies.md). This workstream therefore judges **the real-time chain, not a strategy.**

| Hypothesis | Statement                                                                                                                               |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| H1         | Bars built in real time from a live feed lead to the same decisions, orders and fills as a replay of the same recorded feed            |
| H2         | The chain survives what a replay never meets: feed gaps, stale prices, a restart in the middle of a session, a manual kill switch       |
| H3         | The cost model of the simulator stays an honest account of the live spread of the instrument the framework trades                      |

Decided in advance:

- The strategies that drive the run are rejected references. Their paper returns are reported but judge nothing, and **reopen no rejected family**: a family is reopened only for a new hypothesis, never for a new period.
- No threshold of the research workstreams is changed. The checks below are new and only concern the chain.
- No order reaches a broker, demonstration accounts included. Orders to a demonstration account are the DEMO mode, with its own protocol.

## Feed source

Three sources were considered: IG, whose conditions set the [default costs](instrument-decision.md#results); cTrader, a [candidate broker platform](../product/execution.md#brokers) offered by several brokers; and Dukascopy's JForex, the source of the [tick store](tick-data.md). The facts below come from their public pages, read on 3 and 4 December 2026.

| #   | Criterion                              | IG                                                                                                            | cTrader Open API                                                                                       | JForex                                                                                                    |
| --- | -------------------------------------- | ------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------- |
| F0  | API on a demonstration account alone   | **No**: an API key needs a live account, to which the demonstration account is linked                         | **Yes**: the API works with demonstration and live accounts, on fully separate servers                 | Yes                                                                                                       |
| F1  | Interface usable from Python           | REST and Lightstreamer streaming; community `trading-ig` library                                              | Official Python SDK, `OpenApiPy`; Protobuf over TLS                                                     | Java SDK only; the FIX API covers foreign exchange only, so no gold                                       |
| F2  | Runs without a graphical terminal      | Yes                                                                                                           | Yes                                                                                                    | Yes                                                                                                       |
| F3  | Account lasting a run of several weeks | Not stated                                                                                                    | Not stated for the broker; to confirm at step 1. Access tokens last about 30 days and refresh          | **No**: a demonstration account expires after 14 days                                                     |
| F4  | Real-time bid and ask of XAU/USD       | Bid and ask streamed                                                                                          | Spot events with bid and ask, after a subscription per symbol; gold depends on the broker             | Ticks from Dukascopy's single feed                                                                        |
| F5  | Same prices as the history             | No                                                                                                            | No                                                                                                     | **Yes**                                                                                                   |
| F6  | Path to the DEMO mode                  | Yes, through the live account                                                                                 | Yes: the same adapter can later send demonstration orders                                              | Dukascopy is not a candidate broker                                                                       |
| F7  | Terms compatible with the framework    | Credentials of a real-capital account in the chain, against the [separation of modes](../product/execution.md) | Demonstration credentials only                                                                         | The terms followed by the [tick guide](../guides/jforex-tick-data.md) forbid automated access to the data |

**Decision of 4 December 2026: cTrader Open API, on a demonstration account.** IG fails F0: its key would come from a live account, which mixes real-capital credentials into a PAPER run. JForex fails F1 for gold and F3. cTrader fails only F5, like IG, so the gap between the broker's quote and the tick store is measured, not assumed.

The broker hosting the demonstration account is chosen at step 1, among cTrader brokers open to a client resident in France and listing XAU/USD. Its quote is not IG's: the default costs stay IG's, and the run measures how far this broker's spread sits from them.

Known limits of cTrader, to design for: 50 requests a second per connection, 5 for history; a heartbeat every 10 seconds; spot prices as integers in units of 1/100,000. The PAPER mode reads no history from the broker: its warm-up comes from the local tick store.

Sources: [IG trading APIs](https://www.ig.com/en/trading-platforms/trading-apis/how-to-use-ig-api), [IG API FAQ](https://net-labs.ig.com/faq.html), [cTrader Open API](https://help.ctrader.com/open-api), [cTrader authentication](https://help.ctrader.com/open-api/account-authentication), [cTrader messages](https://help.ctrader.com/open-api/messages/), [cTrader endpoints](https://help.ctrader.com/open-api/proxies-endpoints/), [JForex API](https://www.dukascopy.com/europe/english/forex/api/jforex-api/), [Dukascopy demonstration account](https://www.dukascopy.com/europe/english/cfd/open-demo-account/), [Dukascopy FIX API](https://www.dukascopy.com/europe/english/forex/api/fix-api/).

## Requirements

| Item          | Rule                                                                                                                                                                                                      |
| ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Command       | `ttf paper`, a command of its own as the [execution modes](../product/execution.md#modes) decide; no option of `ttf backtest` switches to it                                                              |
| Credentials   | Environment variables, never in a configuration file of the repository; the adapter refuses any server other than cTrader's demonstration server                                                        |
| Feed          | A new `QuoteStream` port of the application layer, implemented by a cTrader adapter; adapters of different ports stay unaware of each other                                                                  |
| Recording     | Every quote received is written, before any use, to a local append-only file under the data folder, with its receipt time; it is never committed nor redistributed                                       |
| Bars          | Built in the domain from the mid of the quotes, with the windows and session edges of the [intraday replay](intraday-replay.md#bars); the same code builds the bars of the replay of the recording       |
| Horizon       | Four-hour bars, flat overnight, the day-trading horizon of the [horizons decision](horizons.md)                                                                                                         |
| Decision      | At the close of each bar, as in the replay: the strategy, then the risk manager; the order fills at the next open                                                                                        |
| Fill          | At the live bid or ask of the first quote of the next bar, plus 0.10 USD slippage; the cost is the half-spread observed, not an assumption                                                               |
| Carry         | 6.92 % a year on a position held over the pause, as the defaults; flat overnight pays none                                                                                                               |
| Portfolio     | 5,000 fictitious USD, one ounce at most, no leverage, no short sale                                                                                                                                       |
| Stale feed    | No new position on a bar whose last quote is more than 60 seconds older than its close; a held position is kept and the refusal is logged                                                                |
| Journal       | The decision journal of the replay, written line by line to disk, so that a restart reads it back                                                                                                        |
| Restart       | On start, the position, the cash and the risk state are rebuilt from the journal; an order already journaled is never sent again                                                                        |
| Kill switch   | `ttf paper kill` engages it from another terminal; the run sees it before the next decision, and only a human lifts it                                                                                   |
| LIVE          | Absent: no code path reaches a real-capital account                                                                                                                                                       |

## Run

| Item       | Choice                                                                                                                                                                    |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Duration   | Four consecutive weeks of market sessions, about 20 sessions and 120 four-hour bars                                                                                      |
| Strategies | Two runs side by side on the same feed: buy-and-hold of one ounce, held flat overnight, and the moving average of 60 bars, the selection of its last fold in [2025](intraday-strategies.md#results) |
| Warm-up    | The moving average reads its first 60 bars from the tick store, up to the last imported day, then from the feed                                                          |
| Incidents  | Five restarts forced by killing the process during a session, at times drawn before the run, and one manual kill switch in the last week                                 |

The moving average is kept for its trading frequency, 170 to 332 round trips a year: it exercises orders, fills and the flat overnight every session. Buy-and-hold held flat overnight exercises the session edges with one round trip per session.

## Acceptance checks

The chain passes when it meets all five. They were fixed on 3 December 2026, before any connection to a feed.

| #   | Check        | Met when                                                                                                                                                                 |
| --- | ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| P1  | Parity       | A replay of the recorded quotes gives the same bars, targets, orders, fills and portfolio values as the live run, at every bar of both strategies                         |
| P2  | Continuity   | The feed delivers quotes during at least 99 % of the market minutes of the run; every gap above 60 seconds is logged with its start and end                              |
| P3  | Stale feed   | No position is opened on a stale bar: zero violations, checked on the journal                                                                                            |
| P4  | Restart      | After each of the five forced restarts, the position and the cash match the journal, and no order is duplicated or lost                                                  |
| P5  | Kill switch  | After `ttf paper kill`, no entry follows, and a held position exits at the next open                                                                                     |

A failed check stops the run, records its cause, and the run starts again from zero once fixed; the five checks are never relaxed.

## Measures reported

These figures judge nothing. They are reported for the workstreams that will need them.

| Measure                    | Purpose                                                                                                                                                     |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Broker spread at the fills | Median and 95th percentile against IG's documented 0.30 USD, the default, and the tick store's measured spread                                             |
| Gap between the broker and the store | Median gap between the broker's mid and Dukascopy's mid over the same minutes, once the user has imported the run's weeks by a manual JForex export |
| Latency                    | Time from a quote's market time to its receipt, and from a bar's close to its decision                                                                      |
| Paper returns              | Both strategies, net of costs, against the replay of the same weeks                                                                                         |
| Resources                  | CPU, memory and disk of a run, the first technical measures of the [validation](../product/validation.md#performance-measures)                            |

Decided in advance: a broker spread above the measured spread of the store by more than half, in median, reopens the default costs in a workstream of their own. The archived experiments are not replayed.

## Out of scope

- Judging a strategy, position sizing and volatility control: they wait for the first candidate.
- The SHADOW and DEMO modes, orders to a broker, and broker-side stops.
- Any reading of history from the broker, and any automated download from Dukascopy.

## Steps after validation

1. Choose the cTrader broker, open its demonstration account, register the Open API application; confirm F3, F4 and the gold symbol.
2. `QuoteStream` port, cTrader adapter and recording, with tests on recorded quotes only.
3. Bars built from quotes, shared with the replay; P1 checked on a recording before any live run.
4. `ttf paper`, its journal, the restart and `ttf paper kill`.
5. The four-week run, then the results on this page.
