# Brokers and execution modes

[Framing index](README.md) · Version 2.0

## 10. Trading platforms and brokers

The system will rely on a broker-independent architecture through interchangeable connectors.

Only platforms that officially allow automated trading and provide suitable interfaces will be retained.

### Selection criteria

- Explicit permission for algorithmic trading.
- Official API or SDK usable from Python.
- Access to gold-related financial instruments.
- Accessible from France.
- Availability of a demo environment.
- Retrieval of historical and real-time data.
- Automated order sending and management.
- Broker-side protections.
- Fees, spreads and limits compatible with the strategies.
- Ability to run without a graphical terminal, preferably.

### Candidate solutions

| Solution | Particularity |
| --- | --- |
| IG | REST and Streaming API |
| cTrader | Open API and Python SDK |
| Interactive Brokers | Multi-asset trading infrastructure |
| Saxo Bank | OpenAPI and simulation environment |
| MetaTrader 5 | Python integration through the terminal |
| OANDA | Compatibility to check depending on the entity |

The final choice will depend on access conditions, contractual restrictions, available instruments and costs.

Development of the system must be able to start without a broker account, thanks to an independent internal simulator.

## 11. Operating modes

The system will strictly separate several environments.

| Mode | Operation |
| --- | --- |
| BACKTEST | Simulation on historical data |
| PAPER | Fictitious portfolio fed with real-time data |
| SHADOW | Decisions generated without sending orders |
| DEMO | Orders sent to a demo account |
| LIVE | Trading with real capital |

The LIVE mode will be absent or locked in the first versions.

Its possible activation will require an explicit validation of the system, the strategies and the safety mechanisms.

Credentials, configurations and access to demo and live environments will be strictly separated.
