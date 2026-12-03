# Architecture

[Product](index.md)

The framework splits into eleven components grouped in five areas. Data feeds the decision. The risk manager controls every decision before execution. Research tools build and judge strategies and models, and operations tools supervise the whole.

```mermaid
flowchart LR
    data[Market Intelligence] --> providers[Intelligence Providers]
    data --> engine[Strategy Engine]
    providers --> engine
    engine --> risk[Risk Manager]
    risk -->|allowed orders| exec[Execution Engine]
    exec --> broker[(Broker or simulator)]
    engine -.-> audit[Monitoring & Audit]
    risk -.-> audit
    exec -.-> audit
```

## Components

| Area       | Component              | Role                                                                                    | Status    |
| ---------- | ---------------------- | --------------------------------------------------------------------------------------- | --------- |
| Data       | Market Intelligence    | Collect, normalise and check historical, financial, economic and geopolitical data      | Partial   |
| Decision   | Intelligence Providers | Expose statistical algorithms, machine learning models and AI services, local or remote | Partial   |
| Decision   | Strategy Engine        | Generate signals, combine analyses, select strategies and arbitrate decisions           | Partial   |
| Safety     | Risk Manager           | Control exposure and losses independently, with a veto on every order                   | Partial   |
| Execution  | Execution Engine       | Send, modify, track and cancel orders with compatible brokers                           | Simulated |
| Research   | Research Lab           | Simulate, backtest and validate strategies and models                                   | Delivered |
| Research   | Strategy Workbench     | Create, customise and optimise strategies                                               | Minimal   |
| Research   | Model Workbench        | Train, fine-tune and evaluate models                                                    | Planned   |
| Research   | Model Management       | Catalogue, version, deploy and compare approved models                                  | Planned   |
| Operations | Control Center         | Configure the system, read its performance, inspect and control its decisions           | Planned   |
| Operations | Monitoring & Audit     | Log events, track performance, detect anomalies, trace decisions                        | Partial   |

What each partial status covers today:

- **Market Intelligence:** XAU/USD daily bars from two public candle sources, and a Parquet tick store with a lock of counts and fingerprints. `ttf data status` and `ttf data verify` report and check the store. Two macroeconomic series in beta, the 10-year real rate and the ECB EUR/USD rate, collected by `poe data` and read as of their publication; no model reads them yet, and no news data.
- **Intelligence Providers:** a `Classifier` port with a LightGBM adapter, and a Gaussian hidden Markov model in the standard library.
- **Strategy Engine:** one strategy decides the target position at each bar, daily or four-hour, and holding nothing is its only form of abstention. It does not yet combine strategies or select one by regime.
- **Risk Manager:** it refuses short sales, positions above the maximum and orders the cash cannot pay. It forces exits on a stop-loss, a take-profit, a drawdown or a daily loss limit, can hold nothing overnight, and holds a kill switch. Position sizing and volatility control are still to come; see the [risk page](risk.md).
- **Execution Engine:** a simulated broker charges the spread, the slippage and the financing. No broker connector exists yet.
- **Strategy Workbench:** strategies take parameters from the command line, and the walk-forward selects one from a grid on its training data.
- **Monitoring & Audit:** every backtest logs each decision with its indicators, order, fill and portfolio value.

## Layers

The code follows a light hexagonal architecture, and an import contract checks it at every commit.

| Layer            | Holds                                                                                                                    |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------ |
| `domain`         | Pure trading logic in the standard library: bars, orders, portfolio, strategies, risk, metrics, model variables, regimes |
| `application`    | Use cases and ports: `BarSource`, `Broker`, `Classifier`; backtest, walk-forward, campaign of folds                      |
| `infrastructure` | Adapters: data sources and tick store, simulated broker, LightGBM                                                        |
| `cli`            | The `ttf` command line                                                                                                   |

Adapters of different ports do not know each other. The risk manager stays independent from strategies, portfolio and metrics.

## Interfaces

| Interface  | Use                                            | Status                                                                                            |
| ---------- | ---------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| CLI        | Automation and advanced use                    | Delivered: `ttf data`, `ttf strategies`, `ttf backtest`, `ttf walk-forward`, with `--json` output, and `ttf report` |
| Python SDK | Developing and extending the framework         | Usable through the package; no stable public API before 1.0                                       |
| Notebooks  | Quantitative research and training             | Planned                                                                                           |
| REST API   | Integration with external systems              | Planned                                                                                           |
| GUI        | Configuration, supervision and experimentation | Planned                                                                                           |

Every interface calls the same engine and services.

## Technologies

| Domain               | In use                              | Candidates still open                    |
| -------------------- | ----------------------------------- | ---------------------------------------- |
| Language             | Python 3.14                         |                                          |
| Data processing      | Polars; NumPy with the `[ml]` extra | Pandas                                   |
| Machine learning     | LightGBM, with the `[ml]` extra     | XGBoost, scikit-learn                    |
| Deep learning        |                                     | PyTorch, Chronos, TimesFM; LoRA and PEFT |
| Optimisation         | Grid search                         | Optuna                                   |
| Inference            |                                     | ONNX Runtime                             |
| Explainability       |                                     | SHAP                                     |
| Historical storage   | Parquet                             | DuckDB                                   |
| Operational database |                                     | PostgreSQL                               |
| Backtesting          | Internal simulator                  | VectorBT, NautilusTrader                 |
| Model tracking       | Experiment manifests                | MLflow                                   |
| API                  |                                     | FastAPI                                  |
| CLI                  | Typer, Rich                         |                                          |
| Graphical interface  |                                     | React, Plotly                            |
| Deployment           |                                     | Docker                                   |
| Remote research      |                                     | Google Colab, Kaggle                     |

A candidate is adopted when a need, a benchmark or a constraint justifies it, never in advance.
