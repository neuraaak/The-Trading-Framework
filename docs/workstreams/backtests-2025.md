# Validation of the 20 moving average on 2025

Next in the workstream · [Test of the investment dates at identical exposure](shifts-2025.md)

Over 312 UTC quoted days, the strategy gains 1,148.51 USD on a simulated capital of 5,000 USD. It ends 544.24 USD behind buy-and-hold of one ounce and 31.29 USD ahead of buy-and-hold of 0.66 ounce.

| Portfolio                | Simulated net return | Max decline at closes | Mean exposure in ounces | Round trips | Simulated costs |
| ------------------------ | -------------------: | --------------------: | ----------------------: | ----------: | --------------: |
| Moving average 20        |             +22.97 % |                6.35 % |                   0.760 |          15 |        9.00 USD |
| Buy-and-hold, 1 ounce    |             +33.85 % |                6.40 % |                   1.000 |           1 |        0.60 USD |
| Buy-and-hold, 0.66 ounce |             +22.34 % |                4.63 % |                   0.660 |           1 |       0.396 USD |

The strategy held one ounce on 237 days. Its 0.63-point lead over the reduced reference comes with a mean exposure higher by about 0.10 ounce and a max decline higher by 1.72 points. This return gap is therefore not enough to establish an edge in the choice of the invested days.

## Protocol and checks

The last 20 closes of 2024, from 9 to 31 December inclusive, initialise the signal used at the open of 1 January 2025. The three portfolios start in cash, trade at the mid price adjusted for costs and liquidate at the close of 31 December. The fixed spread is 0.40 USD per ounce and the slippage 0.10 USD per ounce per execution. Commission, financing and interest are assumed to be zero. The 0.66-ounce reference was set from the exposure measured in 2024.

The CSV calendar check covers every UTC date of 2025 except Saturdays and Good Friday (18 April), quoted Sundays included. Both archived 2024 journals were reproduced, the first 2025 mean recomputed from the December closes, and the balances of both references checked from the initial and final prices. Two 2025 runs produced the same journal.

From the project root, the replay uses the two daily CSV files by Touhid-HZ built from Dukascopy quotes. [2024 source](https://github.com/Touhid-HZ/xauusd-tick-data-2024) · [2025 source](https://github.com/Touhid-HZ/xauusd-tick-data-2025) · [File fingerprints and daily journal](continuous-backtest-2025.json)

```shell
uv run python experiments/backtest_2025.py .tmp/dukascopy/XAUUSD_2024_daily_ohlcv.csv .tmp/dukascopy/XAUUSD_2025_daily_ohlcv.csv
```
