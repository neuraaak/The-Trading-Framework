# Hidden Markov regimes

Previous in the foundations · [LightGBM direction model](lightgbm-direction.md)

This workstream is the second increment of phase 2, light machine learning ([technology levels](../product/strategies-models.md#technology-levels), level 1). It uses a hidden Markov model for what the [candidate models](../product/strategies-models.md#candidate-models) assign to it: identifying market regimes. Unlike the [LightGBM model](lightgbm-direction.md), it predicts no direction. A two-state Gaussian model splits the daily returns of gold into a calm and a turbulent regime, and the strategy holds one ounce in the calm regime only. The hypothesis is that leaving the market in turbulent regimes avoids most of the sharp falls and keeps most of the rise. The two deterministic families, the [20 moving average](walk-forward.md) and [mean reversion](mean-reversion.md), stay the references. The protocol, the model and the thresholds below were fixed on 29 November 2026, before any computation on real data. No change to the model after the first computation.

## Model

| Item         | Choice                                                                                                                                                                                                                                                                                                                                          |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Observations | Close-to-close log returns of the closed sessions                                                                                                                                                                                                                                                                                               |
| Model        | Gaussian hidden Markov model with two states: one mean and one variance per state, a transition matrix and the initial probabilities, seven free parameters                                                                                                                                                                                     |
| Fit          | Baum-Welch from a fixed start: both means at the sample mean, variances at half and twice the sample variance, a probability of 0.95 to stay in a state, equal initial probabilities. Stops when an iteration gains less than 10⁻⁶ of log-likelihood, or after 1,000 iterations. Each variance is at least 10⁻⁶ of the sample variance. No seed |
| Regimes      | The calm state is the state of lower fitted variance                                                                                                                                                                                                                                                                                            |
| Decision     | The forward filter reads the returns of the closed sessions, then the transition matrix projects them on the traded session. One ounce when the probability of the calm state exceeds 0.5, otherwise none                                                                                                                                       |
| Training     | Expanding: every session from 1 January 2019 to the eve of the test fold; fitted once per fold, then frozen while the filter reads the new closes                                                                                                                                                                                               |

The decision uses filtered probabilities only. Smoothed probabilities and the Viterbi path read the sessions after the one they label, so no strategy uses them. The model lives in `trading_framework.domain.regimes`, in the standard library alone: it needs no `[ml]` extra, and the algorithmic engine keeps running without one ([technology levels](../product/strategies-models.md#technology-levels)).

## Protocol

| Item                       | Choice                                                                                                                                                            |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Source and costs           | Those of the [measured spread](measured-spread.md): tick store from 1 January 2020, EV Trading Labs candles of 2019; measured spread, main and × 1.5 under stress |
| Folds, capital, references | The six test folds of the [walk-forward validation](walk-forward.md), from 2020 to 2025, with their references: buy-and-hold of one ounce and at equal exposure   |
| In-sample gap (S8)         | The fitted model replayed over its training sessions from the second one, against buy-and-hold at its in-sample exposure, divided by the training years           |

S8 divides the in-sample gap by the training years, as `trading_framework.application.campaign` does since the [LightGBM workstream](lightgbm-direction.md#reading): an expanding training otherwise compares several years with one.

## Acceptance thresholds

The model becomes a candidate for paper trading when it passes both stages.

1. **Walk-forward:** S1 to S8 of [mean reversion](mean-reversion.md#acceptance-thresholds), unchanged, and a mean gap S3 above that of mean reversion at the measured spread, +1.38 points. An inconclusive walk-forward, with fewer than 12 round trips (S7), does not pass.
2. **Robustness, only if stage 1 passes:** D1 and M1 of the [robustness tests](robustness.md#tests-and-thresholds), unchanged. D1 keeps the model of each fold and decides one session later: the model selects nothing in training, so the delay only concerns the decision. M1 draws its 1,000 placements with the seed 20261129.

Failing stage 1 ends the workstream without running stage 2. Decided in advance, as for mean reversion: a pass makes the strategy a candidate for the paper and shadow phases ([validation chain](../product/validation.md#validation-chain)), never directly for live trading; a fail archives it, to be reopened only for a new hypothesis, such as other observations or more states, never for a new start or threshold.

## Reproduction

`experiments/hmm_regimes.py` fits the model fold by fold, prints the criteria of each stage, the fitted parameters of each fold and the verdict.

## Results

**Verdict: fail at stage 1.** The strategy meets every criterion but S4, with both cost scenarios: in 2023, its drawdown exceeds that of one ounce held all year. Stage 2 did not run. Full output: [hmm-regimes.json](hmm-regimes.json).

| Criterion                    | Main costs | Stress costs | Threshold               | Met |
| ---------------------------- | ---------: | -----------: | ----------------------- | --- |
| S1 mean return               |    +8.99 % |      +7.98 % | > 0 %                   | yes |
| S2 folds ahead               |          5 |            5 | ≥ 4                     | yes |
| S3 mean gap                  |      +3.70 |        +3.55 | ≥ +1.0, and above +1.38 | yes |
| S4 drawdown within one ounce |         no |           no | every fold              | no  |
| S5 worst fold                |    −3.08 % |      −3.95 % | ≥ −10 %                 | yes |
| S7 round trips               |        174 |          174 | ≥ 12                    | yes |
| S8 test over training        |      24.46 |        23.45 | ≥ 0.5                   | yes |

Main costs, returns in % and gaps in points; the volatilities are the daily standard deviations of the fitted states:

| Year |  Return | One ounce | Max DD | Max DD 1 ounce | Gap to equal exposure | In-sample gap a year | Round trips | Mean exposure | Calm / turbulent volatility | Probability of staying calm |
| ---- | ------: | --------: | -----: | -------------: | --------------------: | -------------------: | ----------: | ------------: | --------------------------- | --------------------------: |
| 2020 | +4.95 % |   +5.80 % |   1.33 |           5.83 |                 +3.46 |                −0.45 |          11 |         0.256 | 0.50 % / 0.94 %             |                       0.994 |
| 2021 | −3.08 % |   −3.32 % |   5.68 |           5.69 |                 −0.21 |                −0.59 |          24 |         0.864 | 0.54 % / 1.56 %             |                       0.935 |
| 2022 | −0.76 % |   −1.91 % |   7.87 |           9.10 |                 +0.86 |                +0.61 |          39 |         0.845 | 0.50 % / 1.48 %             |                       0.868 |
| 2023 | +4.54 % |   +2.75 % |   5.86 |           5.24 |                 +1.95 |                +0.94 |          16 |         0.941 | 0.45 % / 1.33 %             |                       0.711 |
| 2024 | +9.38 % |   +8.80 % |   3.88 |           4.06 |                 +1.71 |                +0.20 |          36 |         0.872 | 0.46 % / 1.34 %             |                       0.764 |
| 2025 | +38.90 % |  +30.41 % |   3.41 |           6.68 |                +14.44 |                +0.19 |          48 |         0.804 | 0.43 % / 1.26 %             |                       0.680 |

## Reading

- **The verdict rests on S4 alone, and it applies.** In 2023, the strategy holds 0.94 ounce on average and its drawdown reaches 5.86 % against 5.24 % for the full ounce; 2021 passes by 0.02 point only. The thresholds were fixed before the computation: the strategy is not a candidate, and S4 is not relaxed after the fact.
- **The lead in test is not explained by the fit.** In sample, the strategy leads its reference by 0.15 point a year; out of sample, by 3.70. S8 passes with a ratio of 24 because its denominator is close to zero, not because the test confirms the training. Without 2025, which brings +14.44 points, the mean gap falls to +1.55.
- **The model drifts from regimes to a mixture.** Fitted on 2019 alone, the calm state is persistent (0.994) and the strategy trades 11 times. Each later year makes the calm state less persistent, down to 0.68 in the 2025 fold: the turbulent state then labels isolated large returns more than a regime, and the strategy trades 48 times. The calm state is always the state of lower variance, so the labels never swapped between folds.
- **Decision applied:** the calm-regime strategy is archived as rejected, and MM20 and mean reversion stay the references. A later workstream may reopen the family only with a new hypothesis, such as other observations or more states, under a new protocol. The model stays: `trading_framework.domain.regimes` fits a Gaussian HMM in the standard library and filters it without reading the future.
