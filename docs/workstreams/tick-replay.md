# Walk-forward replay on tick data

Previous in the foundations · [Tick, minute and daily data](tick-data.md)

This workstream replays the two archived walk-forward campaigns, the [20 moving average](walk-forward.md) and [mean reversion](mean-reversion.md), on the daily bars derived from the tick store instead of the EV Trading Labs and Touhid-HZ candles. It checks that the engine reaches the same decisions and results on the new source, before later workstreams read the spread and the minute bars from it. The protocol and the thresholds below were fixed on 28 November 2026, before any computation on real data.

## Protocol

| Item                              | Choice                                                                                                                                                                   |
| --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Candle source                     | That of the archived campaigns: EV Trading Labs candles until 31 December 2023, then Touhid-HZ candles                                                                   |
| Tick source                       | EV Trading Labs candles of 2019, then the daily bars of the tick store from 1 January 2020                                                                               |
| Folds, capital, costs, references | Those of the [walk-forward validation](walk-forward.md): six yearly test folds from 2020 to 2025, main and stress costs, buy-and-hold of one ounce and at equal exposure |
| Strategies                        | The 20 moving average, and mean reversion with its grid and selection rule                                                                                               |

The store starts on 30 December 2019, so the training year of the 2020 fold keeps the EV candles of 2019. The spread stays the fixed one of the cost scenarios; the spread measured in the ticks is left to a later workstream.

## Acceptance thresholds

The tick source replaces the candles in the following workstreams when it meets every threshold, for both strategies and both cost scenarios.

| #   | Criterion | Threshold                                                                                                             |
| --- | --------- | --------------------------------------------------------------------------------------------------------------------- |
| R1  | Calendar  | Same sessions in each fold                                                                                            |
| R2  | Decisions | Same trading days, actions and target positions in each fold; mean reversion selects the same parameters in each fold |
| R3  | Returns   | Net return of each fold within 0.05 point of the candle replay, for the strategy and both references                  |
| R4  | Verdicts  | Unchanged: fail for the 20 moving average, pass for mean reversion                                                    |

The candles and the ticks come from the same Dukascopy quotes. Their opens and closes agree within 0.005 USD from 2020 to 2023 and within 0.001 USD in 2024 and 2025 (see [Checks](tick-data.md#checks)). For one ounce on 5,000 USD, 0.005 USD moves a fill by 0.0001 point, so R3 leaves room for a few dozen fills a fold. A decision flipped by a close near its threshold shows in R2.

Failing a threshold keeps the candles as the reference and documents the divergent days.

## Reproduction

`experiments/tick_replay.py` runs both sources and prints the comparison. Its manifest pins the candle files by their fingerprint, and the tick days by the fingerprint of their lines in the store lock.

## Results

**Verdict: pass.** The tick source meets R1 to R4 for both strategies and both cost scenarios. It becomes the source of the following workstreams. Full output: [tick-replay.json](tick-replay.json).

| Criterion | Result | Threshold | Met |
| --- | --- | --- | --- |
| R1 calendar | Same sessions in every fold | Same sessions | yes |
| R2 decisions | Same trades in every fold; same mean reversion parameters in every fold | Same decisions | yes |
| R3 returns | Largest gap 0.0005 point, over every fold, strategy and reference | ≤ 0.05 point | yes |
| R4 verdicts | Moving average: fail; mean reversion: pass | Unchanged | yes |

The candle side of the replay reproduces the archived [walk-forward](walk-forward.json) and [mean reversion](mean-reversion.json) folds exactly. The manifest pins 2,192 tick days, from 1 January 2020 to 31 December 2025.

## Reading

- **The switch changes nothing measurable.** The largest gap, 0.0005 point, is about 0.03 USD on 5,000 USD: the rounding of the candles, not a difference in the quotes. No close sits close enough to a threshold to flip a decision.
- **The verdicts and their fragility are those of the archives.** Mean reversion still passes on few trades, with 2024 carrying most of the lead. The replay confirms the data, not the edge.
- **The 2020 fold still trains on EV candles.** The store starts on 30 December 2019. Its first fold therefore splices two sources, as the 2024 fold of the archived campaigns did.
