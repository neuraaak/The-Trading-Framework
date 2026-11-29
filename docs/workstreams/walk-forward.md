# Walk-forward validation

Previous in the foundations · [Framework foundations](foundations.md)

This workstream adds walk-forward testing ([validation chain](../product/validation.md#validation-chain)) to the framework and applies it first to the two deterministic references: the 20 moving average and buy-and-hold. The protocol and the acceptance thresholds below were fixed on 28 November 2026, before any computation on real data.

## Protocol

| Item            | Choice                                                                                                       |
| --------------- | ------------------------------------------------------------------------------------------------------------ |
| Folds           | Six test folds, one per calendar year from 2020 to 2025                                                      |
| Training        | Rolling: the calendar year before each test fold                                                             |
| Data            | EV Trading Labs from 2019 to 2023, Touhid-HZ for 2024 and 2025                                               |
| Capital         | 5,000 fictitious USD per fold, one ounce at most, no leverage                                                |
| Fold boundaries | Each fold starts flat on its first quoted session and ends with a liquidation at its last close              |
| Main costs      | 0.40 USD spread, 0.10 USD slippage, 5 % annual financing                                                     |
| Stress costs    | 0.60 USD spread, 0.10 USD slippage, 7.5 % annual financing                                                   |
| References      | Buy-and-hold of one ounce, and buy-and-hold at equal exposure: the strategy's mean exposure in the same fold |

The use case `walk_forward` of `trading_framework.application.walk_forward` runs the folds. The selection step only receives the training sessions. The replay keeps them as history, so the moving average is warm on the first tested session. Neither reference has a parameter to fit: for them, training only warms up the indicator.

The 2024 fold computes its first moving averages on EV closes of December 2023, then trades on Touhid-HZ quotes. Both sources derive from Dukascopy quotes at mid price on the same UTC calendar.

## Acceptance thresholds

A strategy passes when it meets every threshold.

| #   | Criterion                                   | Threshold                                                              |
| --- | ------------------------------------------- | ---------------------------------------------------------------------- |
| S1  | Mean net return per fold, main costs        | > 0 %                                                                  |
| S2  | Folds ahead of the equal-exposure reference | ≥ 4 out of 6                                                           |
| S3  | Mean gap to the equal-exposure reference    | ≥ +1.0 point a year                                                    |
| S4  | Max drawdown of each fold                   | ≤ that of buy-and-hold of one ounce on the same fold                   |
| S5  | Worst fold                                  | ≥ −10 %                                                                |
| S6  | Cost robustness                             | S1 to S3 still hold with stress costs                                  |
| S7  | Evidence                                    | ≥ 12 round trips over all folds, otherwise the verdict is inconclusive |
| S8  | Parameters fitted in training only          | Mean out-of-sample gap ≥ 50 % of the mean in-sample gap                |

S3 follows from the 2025 workstream, where a lead of 0.63 point was judged no edge. S8 does not apply to the two references, which fit nothing.

Pipeline check C1: the 2025 fold of the moving average, replayed without financing, must reproduce the archived [2025 validation](backtests-2025.md) exactly.

Decided in advance: the moving average stays a deterministic reference whatever the verdict. A pass would be reported, but would not reopen its study.

## Results

**Verdict: fail.** The 20 moving average meets S1, S5 and S7, and misses S2, S3 and S4, with both cost scenarios. It stays a deterministic reference, as decided above. Full output: [walk-forward.json](walk-forward.json).

Main costs, returns in % and gaps in points:

| Year |   MA20 | Max DD | Round trips | Mean exposure | 1 ounce | Max DD 1 ounce | Equal exposure |   Gap |
| ---- | -----: | -----: | ----------: | ------------: | ------: | -------------: | -------------: | ----: |
| 2020 |  −1.93 |   7.94 |          22 |         0.644 |   +5.80 |           5.83 |          +3.74 | −5.67 |
| 2021 |  +0.09 |   3.24 |          16 |         0.529 |   −3.31 |           5.69 |          −1.75 | +1.84 |
| 2022 |  −0.70 |   5.73 |          17 |         0.483 |   −1.91 |           9.10 |          −0.92 | +0.22 |
| 2023 |  +2.68 |   3.26 |          17 |         0.566 |   +2.77 |           5.24 |          +1.57 | +1.11 |
| 2024 |  +4.03 |   3.89 |          19 |         0.632 |   +8.82 |           4.06 |          +5.58 | −1.55 |
| 2025 | +20.34 |   6.64 |          15 |         0.759 |  +30.42 |           6.68 |         +23.11 | −2.77 |

| Criterion                    | Main costs | Stress costs | Threshold  | Met |
| ---------------------------- | ---------: | -----------: | ---------- | --- |
| S1 mean return               |    +4.08 % |      +3.33 % | > 0 %      | yes |
| S2 folds ahead               |          3 |            3 | ≥ 4        | no  |
| S3 mean gap                  |      −1.13 |        −1.21 | ≥ +1.0     | no  |
| S4 drawdown within one ounce |  no (2020) |    no (2020) | every fold | no  |
| S5 worst fold                |    −1.93 % |      −2.58 % | ≥ −10 %    | yes |
| S7 round trips               |        106 |          106 | ≥ 12       | yes |

The strategy leads the equal-exposure reference in the flat or falling years 2021 to 2023, and lags it in the rising years 2020, 2024 and 2025. The lags are larger than the leads. In 2020, its drawdown of 7.94 % exceeds the 5.83 % of the full ounce, although it held 0.64 ounce on average. The stress costs lower every return without changing a single criterion.

## Checks

- **C1 holds.** The 2025 fold without financing reproduces the archived 2025 validation, journal included, apart from the logged moving average. The walk-forward thus chains the same replay as the earlier workstreams.
- **Joining the sources.** The last EV close, on 29 December 2023, is 2,062.90 USD. The first Touhid-HZ open, on 1 January 2024, is 2,063.58 USD. This gap of 0.68 USD, across the year-end closure, is 0.03 % of the price and far below the largest gap of the EV years (38.25 USD).
- **Consistency with the cost workstream.** In 2025 at 5 %, financing costs the strategy 131 USD and the full ounce 172 USD, as in [the sensitivity study](cfd-costs.md).
- The run is a replay test: `experiments/walk_forward.py` reproduces `walk-forward.json` identically.

Each fold starts flat and liquidates at its last close. It thus pays one round trip a year more than a continuous backtest: for one ounce, 0.60 USD out of 5,000, or 0.01 point.

The [performance measures](../product/validation.md#performance-measures) were added to every fold afterwards, without changing a threshold or a verdict: [Performance metrics](metrics.md).
