# First XAU/USD backtest

Next in the experiment · [Continuous test and per-period results over the rest of 2024](backtests-2024.md)

**Research question.** Over a held-out period, does holding one ounce of gold only while the price is above its moving average give a better net return than buying and holding that same ounce? The first run must also make it possible to rebuild every decision, from the observed close to the cash movement.

## Decisions taken from the framing

### First run executed

Over the 16 held-out UTC days from 20 February to 8 March 2024, the strategy gains **152.89 USD** and buy-and-hold **162.45 USD**, from 5,000 fictitious USD at the start. Both portfolios sell on 8 March. The strategy waits until 22 February to buy, two days after the reference, at a price 9.561 USD per ounce higher.

| Measure                      | Moving average 20 | Buy-and-hold |
| ---------------------------- | ----------------: | -----------: |
| Return after simulated costs |          +3.058 % |     +3.249 % |
| Max drawdown at closes       |          0.1073 % |     0.1071 % |
| Round trips                  |                 1 |            1 |
| Simulated costs              |          0.60 USD |     0.60 USD |

A single round trip per portfolio makes it possible to check the computation and explain the gap. Several periods and market regimes would be needed to assess the strategy.

**Data and assumptions.** The daily mid-price export comes from Dukascopy quotes aggregated by Touhid-HZ. The sample holds the 53 expected dates from 8 January to 8 March 2024, quoted Sundays included, Saturdays excluded. The first 37 days serve for tuning and to initialise the average. The simulator models the spread as a fixed 0.40 USD per ounce and adds 0.10 USD of slippage per execution. Commission, financing and interest on cash are assumed to be zero. The checks cover the daily candles and their calendar. [Data description and provenance](https://github.com/Touhid-HZ/xauusd-tick-data-2024)

**Replay.** From the project root, run `uv run python experiments/first_backtest.py .tmp/dukascopy/XAUUSD_2024_daily_ohlcv.csv`. The journal holds the SHA-256 fingerprint of the file, the signals of the eve, the executed prices and the balances. Two runs produced the same journal. [Source CSV](https://raw.githubusercontent.com/Touhid-HZ/xauusd-tick-data-2024/main/data/daily/XAUUSD_2024_daily_ohlcv.csv) · [Results and daily journal](first-backtest-result.json)

### Initial scope

Phase 1 plans an internal simulator, a deterministic strategy and an independent risk manager. The run takes place on historical data, in fictitious dollars. The choice of the tradable product remains open. [Markets and strategies](../framing/markets-strategies.md) · [Roadmap](../framing/roadmap.md)

## Proposed protocol

| Element         | Assumption for this first run                                                                                                                                                                                                                                      |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Instrument      | One synthetic troy ounce of gold, valued at the XAU/USD spot price in dollars per ounce. The results describe this simulation. A CFD or a future would require its own cost and execution rules.                                                                   |
| Data            | One candle per session with open and close. Keep the provider's session definition. Check on a sample the units, time zone, price type, duplicates and missing sessions. Suspend the test if an unexplained gap affects the signal or an execution.                |
| Signal          | At each close, compute the arithmetic mean of the last 20 closes, current session included. Above the mean, target one ounce. At or below it, target zero. Wait for 20 observations before the first signal.                                                       |
| Orders and risk | If the target differs from the position, simulate the adjustment at the next open. The manager refuses a purchase if cash does not cover the executed price and fees. One ounce at most, with neither leverage nor short selling. Log the reason for each refusal. |
| Costs           | On a purchase, use the ask price; on a sale, the bid price. If the feed gives a mid price, add or subtract half a spread. Then apply the adverse slippage and the commission once per execution. Also set the assumptions for carry and interest on cash.          |
| Reference       | Both portfolios start in cash with the same capital. The reference buys one ounce at the first open of the evaluated period and holds it. For both portfolios, liquidate any position at the last planned close, with the same cost conventions.                   |

## Checks and reading of the result

1. **Check the engine on a hand-computable case.** With 19 closes at 100 USD then one at 120, the mean is 101 and the target turns to one ounce. If the next open is 110 and the control case has zero costs, a 150 USD portfolio must obtain one ounce and keep 40 USD. With 105 USD, the same order must be refused and the balance stay at 105 USD.
2. **Hold out the end of the history.** Propose the oldest 70 % of sessions for tuning and the last 30 % for evaluation. Earlier closes may initialise the average at the boundary. Start both portfolios afresh and use, for the first open, only the signal available on the eve.
3. **Compare the portfolios.** Report the net return on initial capital, its gap with the reference, the max drawdown on daily closing values, the number of round trips and the cumulated costs. The better-return hypothesis holds over this period if the net gap is strictly positive. Drawdown and number of trades give the context of this result.
4. **Check reproducibility.** Archive the data version, the dates, the parameters and the decision journal. A second run must reproduce the orders, balances and metrics, including when the strategy loses money. [Validation and performance](../framing/validation.md)

## To confirm before coding

- **Series and calendar.** Identify the provider, the usage rights, the quote type and the exact bounds of both periods. Check the sample on the tuning part.
- **Capital and costs.** Set the fictitious capital in USD so that the reference can buy one ounce. Quantify spread, slippage, commissions and carry, with their units and justification. If a cost is unknown, keep it as an explicit assumption.
- **Protocol freeze.** Record these choices, the 20-session window and the comparison rule before looking at the performance of the held-out period.
