# The Trading Framework

The Trading Framework is an open Python framework for quantitative trading research. It can test whether a trading strategy has a statistical edge once risks and costs are counted, and it can show that result to someone else. A robot trading gold against the US dollar (XAU/USD) is its first implementation. The robot uses the framework; it is not the framework.

The first goal is not profit. It is an environment that can show, with evidence, whether a strategy deserves real capital. No real capital is committed until a strategy has passed every validation stage and a human has explicitly approved it.

## What it is

- **A research lab.** Strategies and models are replayed on history with costs. They are validated in chronological order against thresholds fixed in advance, and every run can be reproduced.
- **A decision engine with an independent risk manager.** Strategies and models propose a position. A separate risk manager can veto any order, and no model reaches the broker directly.
- **An open framework.** Strategies, models, data sources and brokers are interchangeable components behind stable interfaces. Users can study them, change them and add their own.

## What it is not

- **Not a black box.** Every decision can be traced to the data, signals and rules behind it.
- **Not a promise of returns.** A profitable backtest alone never authorises real trading.
- **Not tied to AI.** The algorithmic engine runs without any machine learning model. A strategy without AI is as legitimate as one built on advanced models.
- **Not tied to a provider.** No broker, data provider, AI vendor or cloud service is mandatory.

## Who it is for

| User         | What they do                                           |
| ------------ | ------------------------------------------------------ |
| Standard     | Run preconfigured strategies and read their results    |
| Advanced     | Change parameters and rules                            |
| Experimenter | Create, train and optimise strategies and models       |
| Developer    | Write plugins and extensions without changing the core |

The project must stay usable on modest hardware, a CPU without GPU, while leaving experimenters free to go further.

## Where it stands

Version 0.22 sits in phase 2, quantitative research, after phase 1, foundations, closed in 0.20. The research loop is complete for daily XAU/USD bars: data store, simulator with measured costs, walk-forward validation, robustness tests, reproducible experiments and a command line. Four strategy families have been judged on daily bars and two on four-hour bars, against thresholds fixed in advance. None has passed, so none is a candidate for paper trading yet. Day trading is confirmed on four-hour bars, the shortest horizon whose costs stay under a tenth of the typical move, and the replay runs on them, flat overnight. The [roadmap](roadmap.md) gives the detail.

## Pages

| Question                                                            | Page                                           |
| ------------------------------------------------------------------- | ---------------------------------------------- |
| Which principles decide between two designs?                        | [Principles](principles.md)                    |
| Which market, data and horizons does the framework cover?           | [Market and scope](scope.md)                   |
| Which components make a decision, control it and execute it?        | [Architecture](architecture.md)                |
| Which strategies and models can it use, and where do they run?      | [Strategies and models](strategies-models.md)  |
| How does an order go from a simulation to a broker?                 | [Execution modes and brokers](execution.md)    |
| How does it limit losses, survive an outage and explain a decision? | [Risk, resilience and explainability](risk.md) |
| What must a strategy pass before it moves forward?                  | [Validation](validation.md)                    |
| How can a user configure and extend it?                             | [Extensibility](extensibility.md)              |
| What is delivered, and what comes next?                             | [Roadmap](roadmap.md)                          |

This documentation reworks the framing document version 2.0, written in French before the first line of code. Its sections are regrouped by product component, and each capability carries its current status.
