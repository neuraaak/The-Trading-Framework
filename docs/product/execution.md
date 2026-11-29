# Execution modes and brokers

[Product](index.md)

The same strategy and risk manager run in every mode; only the destination of the orders changes. The modes are strictly separated, and so are the credentials, configurations and accounts of the demo and real environments.

## Modes

| Mode     | Orders go to                                    | Status                                        |
| -------- | ----------------------------------------------- | --------------------------------------------- |
| BACKTEST | The simulator, on historical data               | Delivered: `ttf backtest`, `ttf walk-forward` |
| PAPER    | A fictitious portfolio fed by real-time data    | Planned, phase 5                              |
| SHADOW   | Nowhere: decisions are logged, not sent         | Planned, phase 5                              |
| DEMO     | A broker's demonstration account                | Planned, phase 5                              |
| LIVE     | A real-capital account                          | Absent                                        |

The mode is part of the command name, for example `ttf backtest` and later `ttf paper`, so that no option can switch a run to another mode by mistake. LIVE stays absent or locked in the first versions. Turning it on requires an explicit validation of the system, the strategies and the safety mechanisms.

## Brokers

Brokers plug in through interchangeable connectors behind the `Broker` port. Development needs no broker account: the internal simulator implements the same port. Only platforms that officially allow automated trading and offer suitable interfaces are considered.

A broker is chosen on these criteria:

- explicit permission for algorithmic trading;
- an official API or SDK usable from Python;
- access to gold instruments;
- availability from France;
- a demonstration environment;
- historical and real-time data;
- automated order submission and management;
- broker-side protections such as stop orders;
- fees, spreads and limits compatible with the strategies;
- preferably, operation without a graphical terminal.

| Candidate           | Feature                                  |
| ------------------- | ---------------------------------------- |
| IG                  | REST and streaming API                   |
| cTrader             | Open API and Python SDK                  |
| Interactive Brokers | Multi-asset trading infrastructure       |
| Saxo Bank           | OpenAPI and a simulation environment     |
| MetaTrader 5        | Python integration through the terminal  |
| OANDA               | Compatibility to check per legal entity  |

The final choice depends on access conditions, contractual restrictions, instruments and costs. No broker is selected yet. The [instrument decision](../workstreams/instrument-decision.md) keeps the gold CFD, and its default costs follow IG's conditions; the broker is chosen in [phase 5](roadmap.md#phase-5-broker-integration) among those offering the instrument.
