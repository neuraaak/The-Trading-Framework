# Measured spread

Previous in the foundations · [Walk-forward replay on tick data](tick-replay.md)

The archived campaigns charge a fixed spread of 0.40 USD, and 0.60 USD under stress. The [cost workstream](cfd-costs.md) found that 0.40 USD underestimates 2025. This workstream charges each execution the spread measured in the ticks at the minute it fills, then replays the [20 moving average](walk-forward.md) and [mean reversion](mean-reversion.md) campaigns. The protocol and the thresholds below were fixed on 28 November 2026, before any computation on real data.

## Protocol

| Item                       | Choice                                                                                                                                |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| Source                     | That of the [tick replay](tick-replay.md): EV Trading Labs candles of 2019, then the daily bars of the tick store from 1 January 2020 |
| Measured spread            | Mean spread of the first minute of the session for a fill at the open, of its last minute for a fill at the close                     |
| Main costs                 | Measured spread, 0.10 USD of slippage, financing at 5 % a year                                                                        |
| Stress costs               | Measured spread × 1.5, 0.10 USD of slippage, financing at 7.5 % a year                                                                |
| Sessions without a measure | The fixed spread of the scenario, 0.40 or 0.60 USD; only the 2019 training sessions of the 2020 fold                                  |
| Folds, capital, references | Those of the [walk-forward validation](walk-forward.md)                                                                               |
| Mean reversion training    | Selection and training gap at main costs, measured spread included                                                                    |

Orders fill at the open, on the first minute of the UTC session, and the last session of each fold liquidates at its close. Both minutes lie within about two hours of the daily reopening, when the spread is wider than over the liquid hours.

## Acceptance thresholds

Each campaign keeps its own thresholds, unchanged: S1 to S7 for the [20 moving average](walk-forward.md#acceptance-thresholds), S1 to S8 for [mean reversion](mean-reversion.md#acceptance-thresholds).

The measured spread replaces the fixed one in the cost scenarios of the following workstreams, whatever the verdicts. If mean reversion passes, it stays the candidate for the robustness tests of the [validation chain](../product/validation.md#validation-chain). If it fails, it loses that status, and those tests are not run on it.

## Reproduction

`experiments/measured_spread.py` measures the spreads, runs both campaigns at the measured and at the fixed spread on the same source, and prints the criteria and verdicts.

## Results

**Verdicts unchanged: fail for the 20 moving average, pass for mean reversion.** Mean reversion selects the same parameters in every fold. Full output: [measured-spread.json](measured-spread.json).

Spread measured at the fill minutes, in USD. The fixed spread is 0.40 USD.

| Year | Sessions | Open, median | Open, 9th decile | Close, median | Close, 9th decile |
| ---- | -------: | -----------: | ---------------: | ------------: | ----------------: |
| 2020 |      312 |         0.47 |             1.17 |          0.48 |              1.25 |
| 2021 |      310 |         0.39 |             0.58 |          0.39 |              0.77 |
| 2022 |      310 |         0.42 |             0.65 |          0.42 |              0.83 |
| 2023 |      309 |         0.34 |             0.72 |          0.35 |              0.64 |
| 2024 |      313 |         0.41 |             0.70 |          0.40 |              0.59 |
| 2025 |      312 |         0.65 |             1.31 |          0.65 |              1.02 |

Main costs, fixed spread against measured spread:

| Criterion                    | Moving average, fixed | Moving average, measured | Mean reversion, fixed | Mean reversion, measured | Threshold  |
| ---------------------------- | --------------------: | -----------------------: | --------------------: | -----------------------: | ---------- |
| S1 mean return               |               +4.09 % |                  +4.03 % |               +1.78 % |                  +1.78 % | > 0 %      |
| S2 folds ahead               |                     3 |                        3 |                     6 |                        6 | ≥ 4        |
| S3 mean gap                  |                 −1.13 |                    −1.19 |                 +1.38 |                    +1.38 | ≥ +1.0     |
| S4 drawdown within one ounce |                    no |                       no |                   yes |                      yes | every fold |
| S5 worst fold                |               −1.93 % |                  −2.07 % |               +0.12 % |                  +0.11 % | ≥ −10 %    |
| S7 round trips               |                   106 |                      106 |                    27 |                       27 | ≥ 12       |
| S8 test over training        |                     — |                        — |                 0.502 |                    0.502 | ≥ 0.5      |

Under stress costs, S1 to S3 still hold for mean reversion: +1.58 %, 6 folds ahead, +1.36 points. The fixed-spread side reproduces the tick folds of the [tick replay](tick-replay.json) exactly.

## Reading

- **The fills cost more than the fixed spread in 2020 and 2025.** The median at the fill minutes reaches 0.47 USD in 2020 and 0.65 USD in 2025; one session in ten exceeds 1 USD in both years. The fixed 0.40 USD fits 2021, 2022 and 2024, and overstates 2023.
- **At one ounce on 5,000 USD, the spread barely moves the results.** A spread wider by 0.10 USD costs one round trip 0.002 point. Mean reversion makes 27 round trips in six years and loses less than 0.01 point a year; the moving average, with 106, loses about 0.06 point.
- **Costs are not what makes mean reversion fragile.** Its verdict still rests on S8, at 0.502 against a threshold of 0.5, and on few trades, with 2024 carrying most of the lead. Under stress, S8 would be 0.497; the protocol only requires S8 at main costs.
- **Decision applied:** the measured spread becomes the spread of the cost scenarios in the following workstreams, and mean reversion stays the candidate for the robustness tests of the [validation chain](../product/validation.md#validation-chain).
