# Framework foundations: package, tests and risk manager

The code of the workstreams lives in the `trading_framework` package, organised as a light hexagonal architecture. The scripts in `experiments/` only keep the protocol of each experiment. The archived replays are reproduced identically, each with its [manifest](experiments.md).

## Decision on the 20 moving average

On XAU/USD, the 20 moving average stays behind buy-and-hold of one ounce over every period tested in 2024 and 2025. At comparable exposure, it shows no edge: in 2025, it leads the 0.66-ounce reference by 0.63 point with a higher exposure, and its investment dates rank 69th out of 90. The 2020–2023 test does not discriminate between calendars.

The strategy becomes a **deterministic reference** of the framework, with no further research. The complement of 1,000 reordered calendars is dropped: it could only refine an already unfavourable result. [2025 shifts](shifts-2025.md) · [2020–2023 shifts](shifts-2020-2023.md)

## Layers

| Layer            | Modules                                                          | Role                                                                                           |
| ---------------- | ---------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| `domain`         | `market`, `orders`, `portfolio`, `risk`, `strategies`, `metrics` | Pure logic: bars, orders and fills, portfolio, risk veto, strategies and metrics               |
| `application`    | `ports`, `backtest`, `walk_forward`                              | `BarSource` and `Broker` ports, and the backtest and [walk-forward](walk-forward.md) use cases |
| `infrastructure` | `data`, `execution`                                              | Touhid-HZ and EV Trading Labs adapters, their splicing, source collection, simulated broker    |

Dependencies always point inward: infrastructure, then application, then domain. Import-linter contracts check it, together with the independence of the risk manager from strategies, portfolio and metrics, and the independence of data adapters from execution adapters.

A strategy only receives the sessions closed before the open to execute and returns a target position. It knows neither the simulator nor the cash. For each order, the use case asks the broker for a quote, submits it to the risk manager, and only then updates the portfolio. No strategy or adapter can bypass the veto. The simulator adds to the journal the indicators requested by the caller. The archived replays thus log the 20 moving average for the strategy and the references alike. The imposed calendars of the shift tests are strategies local to the scripts.

The risk manager refuses an order, with a logged reason, in three cases:

- **insufficient cash**: cash does not cover the executed price, costs included;
- **maximum position exceeded**: more than one ounce held, by default;
- **short sale**: negative resulting position.

A liquidation is never refused, since it brings the position back to zero without spending.

Metrics are recomputed from the journal alone and the initial capital. Each executed order logs its unit cost, so the simulator keeps no counter of its own. Exposure counts the position held between open and close, final liquidation included, as in the 2024 and 2025 workstreams.

## Data

[sources.toml](https://github.com/neuraaak/the-trading-framework/blob/main/src/trading_framework/infrastructure/data/sources.toml) declares each source: HTTPS address, local file name, SHA-256 fingerprint and UTC dates without a session, Saturdays excepted. These fingerprints pin the data version of the archived workstreams. `uv run poe data` downloads the missing files into `.tmp/dukascopy/` and checks the ones already present. A diverging content is never kept: the download fails and the local file stays unchanged. On 27 November 2026, the seven addresses served files identical to the archived versions.

The files stay out of the repository. Both Touhid-HZ repositories are published under the MIT licence, but their data derive from Dukascopy quotes, whose redistribution terms have not been checked. Those of EV Trading Labs have not been checked either.

## Checks

The hand-computable case of the [first run](first-backtest.md) is a test. With 150 USD, buying one ounce at 110 USD leaves 40 USD. With 105 USD, the order is refused and the balance stays at 105 USD. Use-case tests run on in-memory fakes of the ports, without data or network. The replays of the archived workstreams are integration tests, like the published exposures: 167 days out of 253 in 2024, 0.760 ounce on average in 2025 and the invested days of 2020 to 2023. They are skipped when the data in `.tmp/dukascopy/` are missing.

When the code moved to English, the new outputs were translated back to the former French vocabulary and compared key by key with the French archives. All six matched, the logged unit cost aside. The archives were then regenerated with the English vocabulary.

From the project root:

```shell
uv sync
uv run poe check
```

The gate chains formatting, linting, type checking, import contracts and tests. `pre-commit install` wires the same suite into commits.
