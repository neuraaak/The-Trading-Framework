# Validation

[Product](index.md)

A strategy or a model moves towards real capital only through successive stages, each with acceptance thresholds fixed before its campaign. A profitable backtest is never, on its own, an authorisation to trade for real.

## Validation chain

| Stage                 | Goal                                 | Status                                                                                                                                                               |
| --------------------- | ------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Research              | State the hypothesis                 | In use: each workstream opens with its hypothesis                                                                                                                    |
| Backtesting           | Historical simulation with costs     | Delivered                                                                                                                                                            |
| Out-of-sample testing | Validation on unseen data            | Delivered: test years never seen in training                                                                                                                         |
| Walk-forward testing  | Progressive chronological validation | Delivered: yearly folds from 2020 to 2025 on daily bars, 2021 to 2025 on four-hour bars, [thresholds S1 to S8](../workstreams/walk-forward.md#acceptance-thresholds) |
| Stress testing        | Adverse conditions                   | Delivered: stress costs in every walk-forward; parameter stability, concentration and a one-session delay in the [robustness tests](../workstreams/robustness.md)    |
| Monte-Carlo           | Robustness and uncertainty           | Delivered: random timing of the same trades                                                                                                                          |
| Paper trading         | Real-time simulation                 | Planned                                                                                                                                                              |
| Shadow trading        | Observing decisions                  | Planned                                                                                                                                                              |
| Demo trading          | Validating the execution chain       | Planned                                                                                                                                                              |
| Audit                 | Overall assessment of the results    | Planned                                                                                                                                                              |
| Live trading          | Possible real, controlled operation  | Absent                                                                                                                                                               |

Simulations count fees, spreads, slippage and financing. Liquidity and execution constraints come with the broker connectors. Every candidate is compared with buy-and-hold of one ounce and with buy-and-hold at the same mean exposure, so that a lead cannot come from exposure alone.

## Performance measures

| Measure          | Goal                              | Status                                                      |
| ---------------- | --------------------------------- | ----------------------------------------------------------- |
| Net return       | Profitability after costs         | Delivered                                                   |
| Maximum drawdown | Largest loss from a peak          | Delivered                                                   |
| Sharpe ratio     | Risk-adjusted return              | Delivered                                                   |
| Sortino ratio    | Return adjusted for downside risk | Delivered                                                   |
| Profit factor    | Gains over losses                 | Delivered                                                   |
| Expectancy       | Mean gain per trade               | Delivered                                                   |
| Win rate         | Share of winning trades           | Delivered                                                   |
| Stability        | Regularity of the results         | Delivered through the walk-forward: folds ahead, worst fold |
| Robustness       | Resistance to market changes      | Delivered through the robustness tests                      |

Predictive measures are planned with the next models: prediction error, directional accuracy, probability calibration, interval quality, stability over time and resistance to regime changes. Technical measures come with the PAPER mode: CPU, memory and GPU use, inference latency, training cost, cost of remote services, availability and recovery time after an incident.

## Champion and Challenger

The Champion is the strategy or model currently approved. Challengers run beside it in simulation, without any effect on actual decisions, and are compared under the same conditions. A Challenger becomes a candidate to replace the Champion only with sufficiently robust results, and the replacement needs a new validation.

The framework may also watch model drift, performance decay and structural market changes. No continuous learning may change the behaviour of an active strategy without prior control. No Champion exists yet: no strategy has passed the walk-forward and robustness stages.

## Reproducibility

Each experiment keeps what its reproduction needs:

| Element                                            | Status                                                              |
| -------------------------------------------------- | ------------------------------------------------------------------- |
| Strategy version, parameters, hyperparameters      | Delivered: script fingerprint and framework version in the manifest |
| Data sets and periods                              | Delivered: source fingerprints and the pinned tick days             |
| Dependency versions                                | Delivered: fingerprint of the dependency lock                       |
| Simulation conditions, fees, execution assumptions | Delivered: in the script and its archived output                    |
| Random seeds                                       | Delivered: declared with the experiment, never changed afterwards   |
| Financial and statistical results                  | Delivered: archived output, replayed by the test suite              |
| Base model and adapter versions                    | Planned, with Model Management                                      |

`uv run poe experiments` replays every archived experiment; the tests check the archives still match. Strategy Packs and Model Packs, to import, export and share complete configurations, are planned. A community catalogue of strategies, indicators, models and extensions may follow, within the licences of the models, software and market data used.
