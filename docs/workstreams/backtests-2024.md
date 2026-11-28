# XAU/USD backtests from 11 March to 31 December 2024

Next in the workstream · [2025 validation with two exposure references](backtests-2025.md)

The 20-close moving average underperforms buy-and-hold by **5.07 points** over 253 quoted days. It holds one ounce on 167 days (66.0 %). The largest decline observed at closes reaches 3.86 %, against 3.97 % for the reference.

| 2024 period                        | Strategy return | Reference return | Drawdown strategy / reference | Strategy round trips | Strategy costs | Days in position |
| ---------------------------------- | --------------: | ---------------: | ----------------------------: | -------------------: | -------------: | ---------------: |
| 11 March – 31 December, continuous |         +3.77 % |          +8.84 % |               3.86 % / 3.97 % |                   15 |       9.00 USD |        167 / 253 |
| 11 – 31 March                      |         +1.27 % |          +1.27 % |               0.77 % / 0.77 % |                    1 |       0.60 USD |          17 / 17 |
| April – June                       |         −0.72 % |          +1.57 % |               3.92 % / 2.56 % |                    7 |       4.20 USD |          38 / 78 |
| July – September                   |         +4.18 % |          +6.20 % |               2.15 % / 2.03 % |                    5 |       3.00 USD |          68 / 79 |
| October – December                 |         −1.00 % |          −0.24 % |               3.65 % / 4.31 % |                    5 |       3.00 USD |          44 / 79 |

Each row restarts from 5,000 USD and liquidates at its last close. The four short tests overlap the dates of the continuous test and their results do not add up. The reference makes one round trip at 0.60 USD in each test. The extra rotation cost of the continuous test amounts to 8.40 USD, about 0.17 point of initial capital.

The mid prices, the one-ounce size, the fixed 0.40 USD spread and the 0.10 USD slippage per execution come from the [first run protocol](first-backtest.md). Interest, commissions and carry costs are assumed to be zero. Each open uses the 20 previous UTC closes. The file holds short candles on Sundays. The calendar applied to this period excludes Saturdays and Good Friday (29 March). Exposure counts the days spent in position between open and close, final liquidation included.

## Replay

From the project root, the following command produces the [daily journal of the continuous test](continuous-backtest-2024.json).

```shell
uv run python experiments/first_backtest.py .tmp/dukascopy/XAUUSD_2024_daily_ohlcv.csv --evaluation 2024-03-11 --end 2024-12-31
```

For the four short tests, use the bounds of the table in the `--evaluation` and `--end` arguments. The SHA-256 fingerprint of the CSV matches the one of the first run. The initial journal was reproduced line by line and each new run replayed identically.
