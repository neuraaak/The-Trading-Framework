# Roadmap

[Product](index.md)

The roadmap has seven phases. Phases may overlap: a later phase can start before an earlier one ends, when a delivery needs it. Each delivery carries a number x.y, with x the phase and y its rank among the deliveries of that phase. A planned item gets its number when it is delivered.

## Phase 1: foundations

Goal: simulate a strategy honestly, from the market data to the net result after costs.

| #    | Delivery                                                                                                                                                                                                                                                 | Version |
| ---- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| 1.1  | [Framework foundations](../workstreams/foundations.md): hexagonal layers, simulator, risk manager veto, 20 moving average and buy-and-hold, [first backtests](../workstreams/first-backtest.md), [gold CFD cost assumption](../workstreams/cfd-costs.md) | 0.1.0   |
| 1.2  | [Performance metrics](../workstreams/metrics.md): Sharpe, Sortino, win rate, profit factor, expectancy                                                                                                                                                   | 0.3.0   |
| 1.3  | [Mean reversion](../workstreams/mean-reversion.md), a second deterministic family                                                                                                                                                                        | 0.5.0   |
| 1.4  | [Tick data import](../workstreams/tick-data.md) from JForex exports                                                                                                                                                                                      | 0.6.0   |
| 1.5  | [Local data folder and yearly tick import](../guides/jforex-tick-data.md)                                                                                                                                                                                | 0.7.0   |
| 1.6  | Local tick lock and the 2020–2025 tick store                                                                                                                                                                                                             | 0.8.0   |
| 1.7  | [Walk-forward replay on tick data](../workstreams/tick-replay.md): the tick store becomes the source                                                                                                                                                     | 0.10.0  |
| 1.8  | [Measured spread](../workstreams/measured-spread.md): the spread of the fill minute becomes the default cost                                                                                                                                             | 0.11.0  |
| 1.9  | [Instrument decision](../workstreams/instrument-decision.md): the gold CFD stays, on documented conditions; 6.92 % carry by default                                                                                                                      | 0.17.0  |
| 1.10 | [Risk manager](../workstreams/risk-manager.md): stop-loss, take-profit, drawdown limit and kill switch, checked on the closes                                                                                                                            | 0.18.0  |
| 1.11 | [Horizons](../workstreams/horizons.md): daily decisions stay the horizon of the references; four-hour bars become the day-trading horizon                                                                                                                | 0.19.0  |
| 1.12 | [Intraday replay](../workstreams/intraday-replay.md): four-hour bars cut at the session edges, carry per session, daily loss limit and flat overnight                                                                                                    | 0.20.0  |

## Phase 2: quantitative research

Goal: judge strategies and models against references, in chronological order, with thresholds fixed in advance and reproducible results.

| #   | Delivery                                                                                                                                                  | Version |
| --- | --------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| 2.1 | [Walk-forward validation](../workstreams/walk-forward.md): yearly folds 2020–2025, thresholds S1 to S8; the 20 moving average is rejected                 | 0.2.0   |
| 2.2 | [Experiment tracking](../workstreams/experiments.md): manifests, fingerprints, replays checked by the tests                                               | 0.4.0   |
| 2.3 | [Robustness tests](../workstreams/robustness.md): parameter stability, concentration, delay, random timing; mean reversion is rejected                    | 0.12.0  |
| 2.4 | [LightGBM direction model](../workstreams/lightgbm-direction.md): light machine learning; rejected                                                        | 0.13.0  |
| 2.5 | [Hidden Markov regimes](../workstreams/hmm-regimes.md): regime identification; rejected                                                                   | 0.16.0  |
| 2.6 | [Macroeconomic data](../workstreams/macro-data.md), in beta: 10-year real rate and ECB EUR/USD rate, read as of their publication, as global context only | 0.21.0  |
| 2.7 | [Intraday strategies](../workstreams/intraday-strategies.md): moving average and mean reversion on four-hour bars, flat overnight; both rejected          | 0.22.0  |

Planned:

- **Data beyond price:** the macroeconomic series stay in beta, as global context, while their access is complex; a model reads them only later, with its own protocol. Every result so far uses XAU/USD prices alone.
- **Publication calendar:** the release times of US inflation and employment and of the FOMC decisions, from their official calendars; first measured on the tick store, then judged as a risk rule.
- **Macroeconomic surprises:** the gap between a release and its consensus, only with a point-in-time source whose licence allows the data to be pinned locally.
- **Strategy optimisation:** Bayesian search of parameters inside the training folds.

## Phase 3: advanced models

Planned:

- Pretrained time series models: Chronos, TimesFM.
- Fine-tuning and LoRA.
- Remote training.
- Local and remote inference.
- Fundamental analysis, and optional natural language processing. Its protocol settles, before any computation: the knowledge a pretrained model holds of the tested period, judged on data after its training or with a model trained before it; a dated text source under licence; scores computed once and pinned like data; factual variables rather than a direction predicted by the model.
- Model Workbench.

## Phase 4: user ecosystem

| #   | Delivery                                                                                                     | Version |
| --- | ------------------------------------------------------------------------------------------------------------ | ------- |
| 4.1 | `ttf` command line                                                                                           | 0.9.0   |
| 4.2 | Command line for data and backtests: `ttf data import`, `status`, `verify`, `ttf strategies`, `ttf backtest` | 0.14.0  |
| 4.3 | `ttf walk-forward`                                                                                           | 0.15.0  |
| 4.4 | `ttf report`: static HTML report of a backtest, from its `--json` output                                     | 0.23.0  |

The command line came early, to run the research of phases 1 and 2 without scripts.

Planned:

- Strategy Workbench.
- Python SDK and plugin system.
- REST API.
- Graphical interface.
- Decision Inspector.
- Import and export of configurations: Strategy Packs and Model Packs.

## Phase 5: broker integration

Planned:

- Broker connectors.
- Real-time data.
- Paper and shadow trading.
- Execution on demonstration accounts.
- Interruptions, reconciliation and degraded operation.

## Phase 6: extended validation

Planned:

- Prolonged validation in simulation, including stress testing in real time.
- Champion and Challenger comparison.
- Financial and technical audit.
- Criteria that would authorise the LIVE mode.

## Phase 7: possible operation

Only after an explicit validation: progressive trials with limited capital and reinforced safety mechanisms.
