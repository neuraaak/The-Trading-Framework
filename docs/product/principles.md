# Principles

[Product](index.md)

Twelve principles guide the design. When two choices conflict, these principles decide. They fall into four groups, and each one comes with a rule the framework applies today or will apply when the capability exists.

## Safety first

| Principle        | Rule                                                                                                                                                                                     |
| ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Risk First       | The risk manager is independent from strategies and models, and it can veto any order. Its code may not import strategy, portfolio or metric code; an architecture contract checks this. |
| Validation First | Acceptance thresholds are fixed before any computation on real data and are never relaxed afterwards. A pass moves a strategy one stage forward, never straight to live trading.         |

The LIVE mode is absent from the first versions. Turning it on will require an explicit validation of the system, the strategies and the safety mechanisms.

## Independence

| Principle              | Rule                                                                                                                     |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| AI Agnostic            | The algorithmic engine needs no model. Machine learning dependencies are an optional extra, `the-trading-framework[ml]`. |
| Broker Agnostic        | Orders go through a `Broker` port. Development needs no broker account: an internal simulator implements the port.       |
| Data Provider Agnostic | Bars come through a `BarSource` port. Each source is an adapter, and several sources can be spliced on one calendar.     |
| Local First            | Everything runs on a personal computer, on CPU. Data, tick store and results stay on the user's machine.                 |
| Cloud Optional         | Remote services may train or serve models. None is ever required, and their costs must stay under control.               |

## Openness

| Principle            | Rule                                                                                                                               |
| -------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| Extensible by Design | Strategies, models, data sources, brokers and risk policies are components behind documented interfaces.                           |
| User Empowerment     | Users can inspect, change and replace any component. Nothing works only as a command whose mechanism stays hidden.                 |
| API First            | Every capability is available from Python. The command line, and later the REST API and graphical interface, call the same engine. |

## Trust

| Principle             | Rule                                                                                                                                                 |
| --------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| Explainable by Design | Every decision is logged with the data and indicators it used. An internal score is never presented as a probability of success without calibration. |
| Reproducible Research | Each experiment keeps its script, data fingerprints, parameters, seed, dependency lock and results. A fresh clone replays it identically.            |

## Consequences

- **Simplicity must earn its replacement.** A more complex model is kept only if it measurably beats simpler alternatives, after costs.
- **Abstention is a decision.** The engine must be able to stay out of the market when conditions are not favourable enough.
- **Licences are respected.** Shared models, data and software follow their own licences. Market data is not redistributed with the framework.
