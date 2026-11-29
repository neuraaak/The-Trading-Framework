# LightGBM direction model

Previous in the foundations · [Robustness of mean reversion](robustness.md)

This workstream brings the first model of phase 2 of the [roadmap](../product/roadmap.md#phase-2-quantitative-research), light machine learning ([technology levels](../product/strategies-models.md#technology-levels), level 1). A LightGBM classifier estimates the probability that the gold price rises from one open to the next, and a strategy holds one ounce when that probability exceeds one half. The two deterministic families, the [20 moving average](walk-forward.md) and [mean reversion](mean-reversion.md), are its references. The protocol, the model, its variables and the thresholds below were fixed on 28 November 2026, before any computation on real data. No hyperparameter changes after the first computation.

## Model

| Item       | Choice                                                                                                                                                                                                                                                                                                          |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Label      | 1 when the open of the next session is above the open of the session, otherwise 0: the price move of one ounce bought at the open and sold at the next open                                                                                                                                                     |
| Variables  | Known before the open of the session: the last five close-to-close returns, the last overnight gap and open-to-close return, the 20-session volatility of returns, the distance of the last close to its 20- and 50-session moving averages, its 20-session z-score, and the weekday of the last closed session |
| Classifier | LightGBM, binary objective: 200 trees, learning rate 0.05, 7 leaves, at least 20 rows a leaf, 80 % of the rows and of the variables per tree, seed 20261128, one thread, deterministic mode                                                                                                                     |
| Decision   | One ounce when the predicted probability exceeds 0.5, otherwise none                                                                                                                                                                                                                                            |
| Training   | Expanding: every session from 1 January 2019 to the eve of the test fold, from the first session with all its variables; refitted once per fold                                                                                                                                                                 |

The variables use the closed sessions only, and a training row needs the next open, so no row reads the test fold. The classifier is an optional dependency, `the-trading-framework[ml]`: the algorithmic engine runs without it ([technology levels](../product/strategies-models.md#technology-levels)).

## Protocol

| Item                       | Choice                                                                                                                                                            |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Source and costs           | Those of the [measured spread](measured-spread.md): tick store from 1 January 2020, EV Trading Labs candles of 2019; measured spread, main and × 1.5 under stress |
| Folds, capital, references | The six test folds of the [walk-forward validation](walk-forward.md), from 2020 to 2025, with their references: buy-and-hold of one ounce and at equal exposure   |
| In-sample gap (S8)         | The fitted model replayed over its own training sessions, against buy-and-hold at its in-sample exposure                                                          |

## Acceptance thresholds

The model becomes a candidate for paper trading when it passes both stages.

1. **Walk-forward:** S1 to S8 of [mean reversion](mean-reversion.md#acceptance-thresholds), unchanged, and a mean gap S3 above that of mean reversion at the measured spread, +1.38 points.
2. **Robustness, only if stage 1 passes:** D1 and M1 of the [robustness tests](robustness.md#tests-and-thresholds), unchanged. D1 delays the variables by one session.

Failing stage 1 ends the workstream without running stage 2.

## Reproduction

`experiments/lightgbm_direction.py` trains the model fold by fold, prints the criteria of each stage and the verdict.

## Results

**Verdict: fail at stage 1.** The model misses S2, S3, S4 and S8, with both cost scenarios, and trails mean reversion on S3. Stage 2 did not run. Full output: [lightgbm-direction.json](lightgbm-direction.json).

| Criterion                    | Main costs | Stress costs | Threshold               | Met |
| ---------------------------- | ---------: | -----------: | ----------------------- | --- |
| S1 mean return               |    +2.35 % |      +1.36 % | > 0 %                   | yes |
| S2 folds ahead               |          2 |            2 | ≥ 4                     | no  |
| S3 mean gap                  |      −1.44 |        −1.79 | ≥ +1.0, and above +1.38 | no  |
| S4 drawdown within one ounce |         no |           no | every fold              | no  |
| S5 worst fold                |    −4.03 % |      −4.86 % | ≥ −10 %                 | yes |
| S7 round trips               |        362 |          362 | ≥ 12                    | yes |
| S8 test over training        |      −0.02 |        −0.03 | ≥ 0.5                   | no  |

Main costs, by fold:

| Fold | Training sessions |  Return | One ounce | Gap to equal exposure | In-sample gap | Round trips | Costs (USD) |
| ---- | ----------------: | ------: | --------: | --------------------: | ------------: | ----------: | ----------: |
| 2020 |               312 | +6.24 % |   +5.80 % |                 +2.97 |        +17.12 |          65 |        55.7 |
| 2021 |               624 | −4.03 % |   −3.32 % |                 −1.72 |        +50.42 |          48 |        29.4 |
| 2022 |               934 | +0.41 % |   −1.91 % |                 +1.55 |        +67.93 |          59 |        39.3 |
| 2023 |             1,244 | −0.79 % |   +2.75 % |                 −2.47 |        +84.60 |          58 |        38.2 |
| 2024 |             1,553 | +3.93 % |   +8.80 % |                 −0.77 |        +96.82 |          66 |        43.7 |
| 2025 |             1,866 | +8.35 % |  +30.41 % |                 −8.22 |       +125.48 |          66 |        70.9 |

## Reading

- **The model learns its training sessions, not the market.** In sample, it leads its reference by 17 to 125 points; out of sample, by −1.44 points a year on average. The in-sample gap covers every training year, so S8 compares several years with one. Spread over its training years, it still exceeds 15 points a year, against a negative mean in test: the conclusion holds either way.
- **It trades often and pays for it.** About 60 round trips a year, against 4 or 5 for mean reversion, cost 30 to 70 USD a fold. Holding about 55 % of the sessions, it misses most of the 2025 rise, which drives the −8.22 points of that year.
- **The daily direction of gold is hard to predict from its own prices.** Twelve price variables and about 300 new sessions a year give a tree ensemble little to learn. The result says nothing yet about regimes, volatility or other targets of the [candidate models](../product/strategies-models.md#candidate-models), nor about richer data such as the minute bars.
- **Decision applied:** the model is not a candidate. No hyperparameter was changed after the first computation. The infrastructure stays: the variables, the classifier port, the model strategy and the LightGBM adapter behind the `[ml]` extra serve the next models.
