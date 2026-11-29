# Robustness of mean reversion

Previous in the foundations · [Measured spread](measured-spread.md)

[Mean reversion](mean-reversion.md) passed its walk-forward thresholds, but barely: S8 at 0.502 against 0.5, 27 round trips in six years, and most of the lead in 2024. The [measured spread](measured-spread.md) left that verdict unchanged. This workstream applies the robustness tests of the [validation chain](../product/validation.md#validation-chain) to decide whether mean reversion stays a candidate. The protocol and the thresholds below were fixed on 28 November 2026, before any computation on real data.

## Protocol

| Item                       | Choice                                                                                                                                                  |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Source and costs           | Those of the [measured spread](measured-spread.md), main costs: tick store from 1 January 2020, measured spread, 0.10 USD of slippage, financing at 5 % |
| Folds, capital, references | Those of the [walk-forward validation](walk-forward.md); the gap is measured against buy-and-hold at equal exposure                                     |
| Strategy                   | Mean reversion, with its grid and selection rule unless a test says otherwise                                                                           |
| Random seed                | 20261128, recorded in the manifest                                                                                                                      |

## Tests and thresholds

Mean reversion stays the candidate for paper trading when it meets every threshold. Failing one of them withdraws that status; it then stays a documented reference.

| #   | Test                                                                                                                                | Threshold                                                                                   |
| --- | ----------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| P1  | Parameter stability: each of the nine grid candidates held fixed over the six folds, without selection                              | At least 5 of the 9 have a mean gap above 0                                                 |
| L1  | Concentration: the six folds of the selected strategy, without the fold of the largest gap                                          | Mean gap of the other five ≥ +0.5 point                                                     |
| D1  | Execution delay: every candidate decides one session later, in training and in test, with the same selection rule                   | Mean gap ≥ +0.5 point                                                                       |
| M1  | Random timing: in each fold, 1,000 placements at random of the same number of trades with the same holding lengths, without overlap | Mean return of the strategy above the 95th percentile of the random mean returns (p ≤ 0.05) |

M1 asks whether the timing of the entries adds anything to an exposure of the same length, in the same years, at the same costs. Gold rose over the period, so a long position held at random already earns money: the bar is the random placement, not zero.

## Reproduction

`experiments/robustness.py` runs the four tests and prints their measures and the verdict.

## Results

**Verdict: fail.** Mean reversion meets P1 and L1, and misses D1 and M1. It loses its status of candidate for paper trading and stays a documented reference, like the 20 moving average. Full output: [robustness.json](robustness.json).

| #   | Measure                                          |      Result | Threshold | Met |
| --- | ------------------------------------------------ | ----------: | --------- | --- |
| P1  | Fixed candidates with a positive mean gap        |      8 of 9 | ≥ 5       | yes |
| L1  | Mean gap without 2024, the best fold             | +0.85 point | ≥ +0.5    | yes |
| D1  | Mean gap with a one-session delay                | +0.41 point | ≥ +0.5    | no  |
| M1  | Share of random timings at or above the strategy |       0.058 | ≤ 0.05    | no  |

Mean gap of each candidate held fixed over the six folds, in points:

| Window | Entry 1.0 | Entry 1.5 | Entry 2.0 |
| -----: | --------: | --------: | --------: |
|     10 |     −0.73 |     +0.87 |     +0.00 |
|     20 |     +1.60 |     +0.95 |     +0.89 |
|     50 |     +2.17 |     +2.46 |     +1.27 |

The selected strategy returns +1.78 % a fold on average. The 95th percentile of the 1,000 random timings reaches +1.84 %. The selected strategy's fold gaps are those of the [measured spread](measured-spread.md) campaign: +4.00 points in 2024, between +0.51 and +1.18 in the other years.

In D1, the training evaluation starts one session later, on the 52nd, so that a delayed candidate with the 50-session window is warm.

## Reading

- **The timing adds too little to an exposure of the same length.** Holding the same runs at random dates, in the same years and at the same costs, does as well as the strategy in 58 draws out of 1,000. Most of its return comes from being long gold in a rising market: random dates with the same exposure earn nearly as much.
- **The lead does not survive a one-session delay.** Deciding a day later cuts the mean gap from +1.38 to +0.41 point. A lead that depends this much on acting at the very next open is more likely noise than a lasting effect.
- **The family is more stable than the selection.** Eight fixed candidates of nine lead their reference, and the 50-session window leads by more than the selected strategy. Choosing that window now, after seeing these results, would fit the test period. A new hypothesis built on it needs its own protocol and data it has not seen.
- **M1 sits close to its threshold.** With 1,000 draws, a p of 0.058 has a sampling error of about 0.007. The protocol fixed the seed and the threshold, and D1 fails on its own, so the verdict does not depend on the draw.
- **Decision applied:** no strategy of the framework is a paper trading candidate. The two deterministic families stay references for the models of phase 2.
