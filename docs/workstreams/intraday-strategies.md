# Intraday strategies on four-hour bars

Previous in the research · [Macroeconomic data](macro-data.md)

The [horizons decision](horizons.md) confirmed four-hour bars for day trading, and the [intraday replay](intraday-replay.md) made them replayable, flat overnight. No strategy has been judged on them yet. This workstream judges the first two, the two deterministic families already studied on daily bars: the moving average and mean reversion. The families, the grids, the selection rule and the thresholds below were fixed on 29 November 2026, before any four-hour replay of a strategy.

## Hypotheses

On daily bars, the [moving average](walk-forward.md) failed and [mean reversion](mean-reversion.md) was rejected by the [robustness tests](robustness.md). The rule of those workstreams reopens a family only for a new hypothesis, not for a new grid. Four-hour bars held flat overnight are one:

| Family         | Hypothesis on four-hour bars, flat overnight                                                     |
| -------------- | ------------------------------------------------------------------------------------------------ |
| Moving average | A trend inside the session lasts long enough to pay its costs, without bearing the overnight gap |
| Mean reversion | A move of several standard deviations inside the session partly reverts before the pause         |

Both families keep their code and their rules: the windows count bars instead of sessions. Flat overnight exits at the close of the last bar of each session; a signal still present reopens the position at the next session's first open, and pays a new round trip.

## Protocol

| Item       | Choice                                                                                                                                                                         |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Bars       | Four-hour bars of the tick store, cut at the session edges, with the risk rule flat overnight in training and in test                                                          |
| Folds      | Five test folds, one per calendar year from 2021 to 2025; the tick store starts in 2020, so 2020 only trains                                                                   |
| Training   | Rolling: the calendar year before each test fold                                                                                                                               |
| Fold edges | A bar belongs to the year of its session's date; each fold starts flat and ends with a liquidation at its last close                                                           |
| Capital    | 5,000 fictitious USD per fold, one ounce at most, no leverage                                                                                                                  |
| Main costs | Measured spread of the fill minute, 0.10 USD slippage, 6.92 % annual carry, the defaults since the [instrument decision](instrument-decision.md); flat overnight pays no carry |
| Stress     | Spread and carry × 1.5                                                                                                                                                         |
| References | Buy-and-hold of one ounce and at equal exposure, held continuously on the same bars: the passive exposure an investor would compare with, carry included                       |

## Grids and selection

| Family         | Grid                                                                                 |
| -------------- | ------------------------------------------------------------------------------------ |
| Moving average | `window` in {6, 12, 30, 60, 120} bars, about one to twenty sessions: five candidates |
| Mean reversion | `window` in {12, 30, 60} bars × `entry` in {1.0, 1.5, 2.0}: nine candidates          |

Each family is judged on its own. In each fold, the candidate of highest training Sharpe among those with at least 3 trades is selected, on the training year from its 121st bar so that the longest window is warm, at main costs; a tie keeps the first in grid order. Without an eligible candidate, the fold stays flat. S8 replays the selected candidate on its training year against buy-and-hold at its in-sample exposure, annualised as in [the campaigns](mean-reversion.md).

## Acceptance thresholds

A family becomes a candidate for paper trading when it passes both stages.

1. **Walk-forward:** S1 to S8 of the [walk-forward validation](walk-forward.md#acceptance-thresholds), unchanged, over five folds: S2 asks 4 folds ahead out of 5 and S7 at least 10 round trips.
2. **Robustness, only if stage 1 passes:** D1 and M1 of the [robustness tests](robustness.md#tests-and-thresholds), unchanged. D1 delays every decision by one bar.

Failing stage 1 ends the study of that family on four-hour bars, without stage 2. Two families are tested: a pass at stage 1 is reported as one of two attempts, and only stage 2 can make it a candidate.

Decided in advance:

- The references stay continuous, with carry. The return of buy-and-hold held flat overnight on the same bars is reported beside them, without entering any criterion: it separates the session's drift from the overnight one.
- The daily families of the archived workstreams are not replayed.

## Engine and command line

The selection and the campaigns take the risk rules, so that training and test both run flat overnight; without a rule, they run as before and the archives replay unchanged. A bar source of four-hour bars feeds the walk-forward, and the broker reads their measured spreads. `ttf walk-forward` takes `--horizon d1|h4` and `--flat-overnight`, as `ttf backtest` does.

## Reproduction

`experiments/intraday_strategies.py` runs both families fold by fold and prints the criteria of each stage and the verdicts.

## Results

**Both families fail stage 1**, so stage 2 is not run. Full output: [intraday-strategies.json](intraday-strategies.json).

| #   | Criterion                        | Moving average | Mean reversion | Threshold  |
| --- | -------------------------------- | -------------- | -------------- | ---------- |
| S1  | Mean net return per fold         | +4.34 %        | −0.54 %        | > 0 %      |
| S2  | Folds ahead of equal exposure    | **3 / 5**      | **0 / 5**      | ≥ 4 / 5    |
| S3  | Mean gap to equal exposure       | **+0.39 pt**   | **−1.72 pt**   | ≥ +1.0 pt  |
| S4  | Drawdown within one ounce        | every fold     | **not 2024**   | every fold |
| S5  | Worst fold                       | −2.45 %        | −2.82 %        | ≥ −10 %    |
| S6  | S1 to S3 at stress costs         | **fail**       | **fail**       | hold       |
| S7  | Round trips                      | 1,082          | 566            | ≥ 10       |
| S8  | Out-of-sample over in-sample gap | 0.80           | **−8.24**      | ≥ 0.5      |

In bold, the criteria missed. Folds at main costs:

| Year | Moving average: selected / return / gap | Mean reversion: selected / return / gap | One ounce | Flat-overnight one ounce |
| ---- | --------------------------------------- | --------------------------------------- | --------- | ------------------------ |
| 2021 | 30 bars / −2.44 % / −0.36 pt            | 60, 2.0 / −2.12 % / −0.99 pt            | −3.99 %   | −6.77 %                  |
| 2022 | 60 bars / −1.09 % / +0.16 pt            | 12, 1.5 / −2.78 % / −1.98 pt            | −2.59 %   | −5.05 %                  |
| 2023 | 60 bars / +2.97 % / +1.89 pt            | 12, 1.0 / +0.33 % / −0.48 pt            | +2.02 %   | +0.11 %                  |
| 2024 | 60 bars / +4.25 % / −0.35 pt            | 12, 2.0 / −2.82 % / −4.42 pt            | +7.89 %   | +6.12 %                  |
| 2025 | 6 bars / +18.03 % / +0.62 pt            | 30, 2.0 / +4.70 % / −0.71 pt            | +29.10 %  | +27.74 %                 |

## Reading

- **The moving average follows gold, without beating it.** Its mean exposure of about half an ounce earns about what half an ounce held continuously earns: a lead of 0.39 point a year, below the 1 point of S3, and gone at stress costs. Its drawdowns stay below those of one ounce, as a half exposure implies.
- **Mean reversion loses inside the session.** It trails its equal-exposure reference in every fold, and its selection does not carry over: the candidates that led in training lose in test, so S8 is negative.
- **Flat overnight trades the carry for spreads.** The moving average makes 170 to 332 round trips a year and pays 128 to 333 USD of spread and slippage, 2.6 to 6.7 % of the capital, while it pays no carry; its reference at equal exposure pays the carry instead.
- **Most of the gold move falls inside the sessions.** In the rising years, one ounce held flat overnight returns nearly as much as one ounce held through, after its spreads on one side and the carry on the other: +27.7 % against +29.1 % in 2025. Leaving the overnight gap aside costs little, but it does not create an edge either.

Decided in advance: both families stay rejected on four-hour bars. They are reopened only for a new hypothesis, not for a new grid.
