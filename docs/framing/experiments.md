# Experiment tracking and sharing

[Framing index](README.md) · Version 2.0

## 18. Continuous improvement

The project may include a Champion / Challenger mechanism.

The Champion will be the currently approved strategy or model.

Challengers will run in parallel in simulation environments, without taking part in actual decisions.

Their performance will be compared under similar conditions.

A Challenger may become a candidate to replace the Champion if it shows sufficiently robust results.

The replacement will require a new validation.

The system may also monitor model drift, performance degradation and structural market changes.

No continuous learning mechanism may freely change the behaviour of an active strategy without prior control.

## 19. Reproducibility and sharing of experiments

Each experiment must keep what is needed to reproduce it:

- Strategy version.
- Version of the base model and of the adapters.
- Parameters and hyperparameters.
- Datasets and periods used.
- Dependency versions.
- Simulation conditions.
- Fees and execution assumptions.
- Random seeds when relevant.
- Financial and statistical results.

A system of Strategy Packs and Model Packs could allow importing, exporting and sharing complete configurations.

Eventually, a community catalogue could host strategies, indicators, models and extensions developed by users.

Sharing must respect the licences of the models, software and financial data used.
