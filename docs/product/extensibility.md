# Extensibility

[Product](index.md)

Users must be able to master, change and extend their trading environment without modifying the core of the engine. The framework offers this through two workbenches and a plugin system behind standard, documented interfaces.

## Strategy Workbench

A user will be able to customise:

- the technical indicators;
- the time horizons;
- the buy and sell conditions;
- the abstention rules;
- the variables the models use;
- the selection and weighting of the models;
- the training parameters;
- the market filters;
- the risk policies;
- the objective functions of the optimisation.

Each configuration can be tested on its own, compared and versioned. Today, strategy parameters are set from the command line, and `ttf walk-forward` selects them from a grid on the training data.

## Model Workbench

A user will be able to choose a pretrained model, import their data, set its hyperparameters, choose a fine-tuning method and configure the training environment. Notebooks for platforms such as Google Colab may be generated for remote experiments. The workbench is planned for phase 3.

## Plugins

A Python SDK will let users write extensions in these categories:

- trading strategies;
- technical indicators;
- machine learning models;
- AI providers;
- data providers;
- broker connectors;
- risk policies;
- optimisation algorithms;
- analysis and reporting tools.

The ports of the application layer, `BarSource`, `Broker` and `Classifier`, are the first of these interfaces: a new data source, broker or classifier is an adapter of its port. A strategy is any callable that turns the closed sessions into a target position.

A plugin may never bypass the safety mechanisms in real execution. The isolation of untrusted plugins remains to be studied before plugins can run outside research.
