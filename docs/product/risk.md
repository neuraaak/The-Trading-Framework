# Risk, resilience and explainability

[Product](index.md)

The risk manager is independent from the prediction models and the strategy engine, and it has a veto over their decisions. Every decision must be open to inspection, including the decision not to trade.

## Risk mechanisms

| Mechanism                                     | Status                                                                                                                                                                    |
| --------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Limit on financial exposure                   | Delivered: a maximum position, one ounce in the studies                                                                                                                   |
| No leverage, no short selling                 | Delivered: orders the cash cannot pay and short sales are refused                                                                                                         |
| Spread and slippage accounting                | Delivered in the simulator; measured spread by default                                                                                                                    |
| Position sizing                               | Planned, with the first candidate for paper trading; one ounce until then                                                                                                 |
| Stop-loss and take-profit                     | Delivered: checked on each close, exit at the next open; see the [risk manager](../workstreams/risk-manager.md)                                                           |
| Daily loss limit                              | Delivered: a loss from the last close of the previous session exits at the next open until the session ends; see the [intraday replay](../workstreams/intraday-replay.md) |
| Flat overnight                                | Delivered: exit at the close of the last bar of each session, so day trading pays no carry                                                                                |
| Drawdown control                              | Delivered: a drawdown limit of the account engages the kill switch                                                                                                        |
| Volatility control                            | Planned, with the first candidate for paper trading                                                                                                                       |
| Limit on the number of positions              | Planned, with several strategies at once                                                                                                                                  |
| Protection against duplicated orders          | Planned, with the broker connectors                                                                                                                                       |
| Position reconciliation after an interruption | Planned, with the broker connectors                                                                                                                                       |
| Manual and automatic kill switch              | Delivered for the replay; its manual command comes with the PAPER mode                                                                                                    |

Every refusal is logged with its reason in the decision journal.

## Degraded operation

| Incident                   | Expected behaviour                           |
| -------------------------- | -------------------------------------------- |
| Language model unavailable | The generative module is disabled            |
| Remote model unavailable   | A validated fallback strategy, or abstention |
| Stale prediction           | The signal is rejected                       |
| Contradictory models       | A validated arbitration, or abstention       |
| Saturated resources        | Optional components are disabled             |
| Data unavailable           | No new position is opened                    |
| Broker unavailable         | Execution is suspended, then reconciled      |
| Risk manager unavailable   | No new position is opened                    |

Open positions should depend as little as possible on models and external services, mainly through protections held on the broker side. Those protections do not rule out losses, especially when the market gaps. Degraded operation matters from the PAPER mode on, so it is planned for [phase 5](roadmap.md#phase-5-broker-integration).

## Decision Inspector

The Decision Inspector will let a user read, for each decision:

- the data available at the time of the decision;
- the signals of the indicators;
- the predictions of the models;
- the identified market regime;
- the contribution of each component;
- the decision rules applied;
- the checks of the risk manager;
- the reasons for taking a position or abstaining;
- the versions of the strategy and models used.

Today, every backtest logs each session: the previous close, the target, the order, its fill and costs, the risk refusals, the indicators of the strategy and the portfolio value. `ttf backtest --journal` shows that log. The inspector itself, and explainability tools such as SHAP for the models that allow them, are planned for [phase 4](roadmap.md#phase-4-user-ecosystem).

An internal score is never presented as a probability of success without calibration and validation.
