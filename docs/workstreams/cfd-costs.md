# Simulated instrument and sensitivity to CFD costs

Next in the foundations · [Framework foundations](foundations.md)

The carry of a CFD narrows the gap between the 20 moving average and buy-and-hold of one ounce. It does not change the conclusion of the study. In 2025, the lead over the 0.66-ounce reference goes from 0.63 point without carry to 0.08 point at 7.5 % a year. In 2024, the strategy stays about 2.1 points behind this reference and 4 to 5 points behind the full ounce. A 0.60 USD spread instead of 0.40 USD costs the strategy about 0.06 point a year.

## Instrument assumption

The simulator models a **spot gold CFD**, of one ounce at most, fully funded in cash: no leverage, no margin and no short selling. Most of the candidate brokers of the framing offer gold CFDs; their access conditions from France remain to be checked. A future would also require modelling expiries, rolls and margin. This choice remains a simulation assumption as long as no broker is chosen. [Brokers and execution modes](../framing/execution.md)

The `CostModel` of `trading_framework.infrastructure.execution.simulated` groups four parameters, all in USD per ounce except the rate:

| Parameter        | Default | Application                                                                         |
| ---------------- | ------: | ----------------------------------------------------------------------------------- |
| Spread           |    0.40 | Half is added to the mid price on a buy and subtracted on a sell                    |
| Slippage         |    0.10 | Additional adverse gap per execution                                                |
| Commission       |       0 | Added to the adverse gap per execution                                              |
| Annual financing |       0 | Rate applied to the position value at the close, for each night until the next open |

The defaults reproduce the archived workstreams. Carry counts one night per calendar day between two sessions, without the triple night some brokers charge, and nothing after the final liquidation. Cash earns no interest. The rates tested are assumptions, not broker conditions.

## Spreads observed in the data

The `avg_spread` column of the Touhid-HZ exports gives the mean spread of each day. Excluding short sessions under 10,000 ticks, its median is 0.384 USD in 2024 and 0.598 USD in 2025, with a 9th decile at 0.421 and 0.809 USD. The fixed 0.40 USD spread thus underestimates 2025. These spreads are Dukascopy's, not those of the future broker.

## Sensitivity

The periods follow the workstreams: 11 March to 31 December 2024 and the year 2025, with 5,000 fictitious USD and the 0.10 USD slippage. The 0.66-ounce reference was set from the 2024 exposure: on that year, it is not an out-of-sample test.

| Period | Annual financing |     MA20 | Buy 1 ounce | Buy 0.66 ounce | Gap MA20 / 1 ounce | Gap MA20 / 0.66 ounce |
| ------ | ---------------: | -------: | ----------: | -------------: | -----------------: | --------------------: |
| 2024   |              0 % |  +3.77 % |     +8.84 % |        +5.84 % |              −5.07 |                 −2.06 |
| 2024   |              5 % |  +2.42 % |     +6.85 % |        +4.52 % |              −4.42 |                 −2.10 |
| 2024   |            7.5 % |  +1.75 % |     +5.85 % |        +3.86 % |              −4.10 |                 −2.11 |
| 2025   |              0 % | +22.97 % |    +33.85 % |       +22.34 % |             −10.88 |                 +0.63 |
| 2025   |              5 % | +20.34 % |    +30.42 % |       +20.08 % |             −10.08 |                 +0.26 |
| 2025   |            7.5 % | +19.03 % |    +28.71 % |       +18.95 % |              −9.68 |                 +0.08 |

The table uses the 0.40 USD spread. In 2025 at 5 %, carry costs the strategy 131 USD and the ounce held all year 172 USD. The strategy is less exposed and thus pays less carry. This saving is not an edge in selecting dates: against a reference of comparable exposure, the lead shrinks as the rate rises. The CSV also holds the 2.5 % rate and the 0.60 USD spread.

The replay uses a script of `experiments/` and the data collected by `uv run poe data`. Two runs produced the same CSV. [Detailed results](cost-sensitivity.csv)

```shell
uv run python experiments/cost_sensitivity.py .tmp/dukascopy/XAUUSD_2024_daily_ohlcv.csv .tmp/dukascopy/XAUUSD_2025_daily_ohlcv.csv
```
