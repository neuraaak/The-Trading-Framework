# Mean reversion on XAU/USD

Previous in the foundations · [Experiment tracking](experiments.md)

This workstream tests a second family of deterministic strategies, after the 20 moving average. Mean reversion buys the dips instead of following the trend, so it tests a different hypothesis. The protocol, the parameter grid, the selection rule and the thresholds below were fixed on 28 November 2026, before any computation on real data.

## Strategy

`MeanReversion(window, entry)` of `trading_framework.domain.strategies` holds one ounce from a close at least `entry` sample standard deviations below the mean of the last `window` closes, until a close back at or above that mean. Without leverage or short selling, it is long only.

The position is rebuilt from the closes alone. Walking back from the eve, the last entry or exit signal decides; without any, the strategy holds nothing. It thus keeps no state between sessions, like the other strategies.

## Protocol

| Item | Choice |
| --- | --- |
| Folds, data, capital, costs, references | Those of the [walk-forward validation](walk-forward.md): six yearly test folds from 2020 to 2025, rolling one-year training, main and stress costs, buy-and-hold of one ounce and at equal exposure |
| Grid | `window` in {10, 20, 50} × `entry` in {1.0, 1.5, 2.0}: nine candidates |
| Training evaluation | On the training year from its 51st session, so that the longest window is warm; same start for all candidates, main costs |
| Selection | Highest training Sharpe among the candidates with at least 3 trades; on a tie, the first in grid order (window, then entry) |
| No eligible candidate | The fold holds no position: return 0, gap 0 |

The selection always uses the main costs; each scenario then applies its own costs to the test fold.

## Acceptance thresholds

S1 to S7 are those of the [walk-forward validation](walk-forward.md#acceptance-thresholds). S8 now applies, since the parameters are fitted in training:

| # | Criterion | Threshold |
| --- | --- | --- |
| S8 | Mean test gap to the equal-exposure reference, against the mean training gap of the selected candidates | ≥ 50 %; fails outright when the mean training gap is ≤ 0 |

The training gap compares the selected candidate with buy-and-hold at its own training exposure, over the same training sessions. Those sessions cover about five sixths of a year, so the training gap is not annualised: S8 compares it as measured.

Decided in advance:

- **Pass**: the strategy becomes a candidate for the paper and shadow phases ([validation chain](../product/validation.md#validation-chain)), never directly for live trading.
- **Fail**: the family is archived as rejected. It is reopened only for a new hypothesis, not for a new grid.

## Results

**Verdict: pass, by a narrow margin.** The strategy meets S1 to S8 with the main costs, and S1 to S3 with the stress costs. As decided above, it becomes a candidate for the paper and shadow phases. The margins below call for the stress and Monte-Carlo tests of the [validation chain](../product/validation.md#validation-chain) before that step. Full output: [mean-reversion.json](mean-reversion.json).

Main costs, returns in % and gaps in points:

| Year | Window / entry | Training gap | Return | Max DD | Round trips | Mean exposure | 1 ounce | Max DD 1 ounce | Equal exposure | Gap |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2020 | 10 / 2.0 | +0.59 | +1.41 | 1.95 | 6 | 0.115 | +5.80 | 5.83 | +0.67 | +0.74 |
| 2021 | 50 / 2.0 | +4.11 | +0.48 | 3.33 | 2 | 0.213 | −3.31 | 5.69 | −0.70 | +1.19 |
| 2022 | 50 / 1.5 | +3.51 | +0.12 | 3.16 | 4 | 0.365 | −1.91 | 9.10 | −0.69 | +0.81 |
| 2023 | 50 / 2.0 | +2.05 | +1.00 | 1.77 | 2 | 0.178 | +2.77 | 5.24 | +0.49 | +0.51 |
| 2024 | 20 / 1.0 | +1.32 | +6.06 | 2.77 | 11 | 0.233 | +8.82 | 4.06 | +2.06 | +4.00 |
| 2025 | 50 / 1.0 | +4.95 | +1.63 | 0.84 | 2 | 0.019 | +30.42 | 6.68 | +0.59 | +1.04 |

| Criterion | Main costs | Stress costs | Threshold | Met |
| --- | ---: | ---: | --- | --- |
| S1 mean return | +1.78 % | +1.59 % | > 0 % | yes |
| S2 folds ahead | 6 | 6 | ≥ 4 | yes |
| S3 mean gap | +1.38 | +1.37 | ≥ +1.0 | yes |
| S4 drawdown within one ounce | yes | yes | every fold | yes |
| S5 worst fold | +0.12 % | −0.22 % | ≥ −10 % | yes |
| S7 round trips | 27 | 27 | ≥ 12 | yes |
| S8 test gap over training gap | 0.502 | 0.497 | ≥ 0.5, main costs | yes |

## Reading

What holds: the strategy leads the equal-exposure reference in every fold, rising and falling years alike, and with both cost scenarios. Its drawdown never exceeds 3.4 %. The 20 moving average led its own equal-exposure reference in three folds only.

What is fragile, by order of weight:

1. **S3 rests on 2024.** Without that fold, the mean gap falls to +0.86 point, below the threshold. One year in six carries the criterion.
2. **S8 passes by 0.002.** The test gap keeps half the training gap with the main costs, and slightly less with the stress costs, where S8 is not part of the protocol.
3. **The evidence is thin.** Three folds out of six hold two round trips each, and the 2025 fold is invested 6 days out of 312. A single trade can turn a fold.
4. **The selection moves.** Five different candidates out of nine are selected in six folds. The windows of 50 dominate, but the entry threshold changes from one year to the next.
5. **The gain is small.** With a mean exposure of 0.19 ounce, the strategy earns +1.78 % a year on average, against +7.10 % for the ounce held all year. Its lead is a lead at equal exposure, not over buy-and-hold.

The pass therefore says that dip buying on gold showed no failure on 2020 to 2025 under the fixed protocol. It does not establish an edge.

The [tick, minute and daily data](tick-data.md) workstream adds tick data exported by hand, from which the M1 and daily bars derive.
