# Performance metrics

Previous in the foundations · [Walk-forward validation](walk-forward.md)

This workstream adds the financial [performance measures](../product/validation.md#performance-measures) that the framework did not compute yet: Sharpe and Sortino ratios, win rate, profit factor and expectancy. Like the earlier ones, they are recomputed from the backtest journal and the initial capital alone, in `trading_framework.domain.metrics`. They describe a result; the walk-forward thresholds fixed beforehand still decide the verdict.

## Definitions

| Metric         | Definition                                                                                                             |
| -------------- | ---------------------------------------------------------------------------------------------------------------------- |
| Session return | Change of the portfolio value from one close to the next, the initial capital standing before the first close          |
| Sharpe ratio   | Mean session return over its sample standard deviation, times the square root of the sessions per year                 |
| Sortino ratio  | Mean session return over the root mean square of the negative returns, taken over every session, times the same factor |
| Trade          | From leaving a flat position to returning to it, final liquidation included                                            |
| Trade result   | Cash at the exit minus cash before the entry: costs and financing paid while open count in the trade                   |
| Win rate       | Share of trades with a positive result                                                                                 |
| Profit factor  | Sum of the gains over the sum of the losses                                                                            |
| Expectancy     | Mean trade result, in USD                                                                                              |

Cash earns no interest in the simulator, so both ratios take a zero risk-free rate. The caller gives the number of sessions per year: the quoted UTC calendar holds about 310, Sundays included, not the 252 of exchange calendars. A ratio without a denominator is left empty: Sharpe on a constant value, Sortino without a losing session, profit factor without a losing trade, and the trade metrics without a trade.

The hand-computed cases are tests. A value going from 100 to 110, 121 and 121 USD has session returns of 0, +10 %, +10 % and 0, for an annualised Sharpe of √3 over four sessions a year. With the 20 moving average replaced by a 3-session one and 0.25 USD per execution, two trades give +0.50 and −1.50 USD: a 50 % win rate, a profit factor of 1/3 and an expectancy of −0.50 USD.

## Walk-forward folds

The [walk-forward](walk-forward.md) report now carries these metrics for each fold. A fold is one calendar year, so its number of sessions serves as the yearly count. Main costs, 20 moving average against the equal-exposure reference and the full ounce:

| Year | Sharpe MA20 | Sharpe equal exposure | Sharpe 1 ounce | Sortino MA20 | Sortino equal exposure | Trades | Win rate | Profit factor | Expectancy (USD) |
| ---- | ----------: | --------------------: | -------------: | -----------: | ---------------------: | -----: | -------: | ------------: | ---------------: |
| 2020 |       −0.32 |                  0.83 |           0.85 |        −0.39 |                   1.12 |     22 |   27.3 % |          0.75 |            −4.39 |
| 2021 |        0.04 |                 −0.67 |          −0.65 |         0.06 |                  −0.86 |     16 |   37.5 % |          1.02 |             0.29 |
| 2022 |       −0.15 |                 −0.34 |          −0.32 |        −0.22 |                  −0.47 |     17 |   29.4 % |          0.86 |            −2.06 |
| 2023 |        0.63 |                  0.53 |           0.54 |         0.96 |                   0.79 |     17 |   35.3 % |          1.70 |             7.87 |
| 2024 |        0.67 |                  1.22 |           1.24 |         0.92 |                   1.69 |     19 |   31.6 % |          1.70 |            10.60 |
| 2025 |        1.76 |                  2.32 |           2.35 |         2.52 |                   3.45 |     15 |   40.0 % |          4.37 |            67.81 |

The ratios confirm the walk-forward reading. The strategy only has the better risk-adjusted return in 2021 to 2023, the years where gold is flat or falling, and loses it in the three rising years. It wins less than one trade in two every year: its gains rest on a few long trends, and its profit factor stays below 1 in 2020 and 2022. Held for the whole fold, each reference makes a single trade, so its win rate and profit factor say nothing.

The figures of the stress scenario are in [walk-forward.json](walk-forward.json). The metrics already archived there are unchanged.

The [experiment tracking](experiments.md) now replays these results from the repository and the collected data alone.
