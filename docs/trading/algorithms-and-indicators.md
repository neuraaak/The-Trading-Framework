# Algorithms and indicators

A trading algorithm has to answer three questions at each decision time. What has it observed? What position does it want? What order would take the current position there? A moving average answers part of the first question. The following example takes it through all three.

## Replay a rule by hand

Suppose the hypothesis is that strength in the gold price persists into the next session. Use the arithmetic mean of the last three completed closes (SMA). At the next open, target one ounce when the last close is strictly above the SMA and zero otherwise. Start flat. Three sessions make the arithmetic visible here. The framework's trend reference uses twenty.

| Session just closed | Last three closes, oldest first |    SMA | Target at next open | Order if earlier orders filled          |
| ------------------- | ------------------------------- | -----: | ------------------: | --------------------------------------- |
| Wednesday           | 100, 102, 104                   |    102 |                   1 | Buy one ounce on Thursday               |
| Thursday            | 102, 104, 105                   | 103.67 |                   1 | Hold the ounce on Friday                |
| Friday              | 104, 105, 103                   |    104 |                   0 | Sell one ounce at the next session open |

The Thursday signal still reads one, but the order size is **target minus current position**, or zero. If Thursday opened at 106, use the executable price around 106 for the purchase. Booking the trade at Wednesday's close of 104 would give the strategy a price from before it could act. During the first two closes the three-session SMA is undefined. Supply earlier history to warm it up or start evaluation later. [Framework walk-forward protocol](../workstreams/walk-forward.md#protocol)

## Select an indicator for the hypothesis

| Question                                       | Indicator and calculation                                                                                                                                                                                | Interpretation and failure mode                                                                                                                                                                                                                                                                         |
| ---------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Where is price relative to its recent level?   | **SMA** sums the latest N closes and divides by N. An **exponential moving average (EMA)** updates the previous average by a fraction of the latest close's deviation. A common fraction is 2 / (N + 1). | Both follow price with a lag. Repeated crossings in a sideways market can generate costs at every reversal. Specify the EMA's starting value to reproduce it.                                                                                                                                           |
| How unusual is a close within its window?      | **Rolling z-score** = (close − window mean) / window standard deviation. A band at mean ± k standard deviations expresses the same threshold in price units.                                             | A score of −2 locates price relative to that window. It gives no probability of a rebound. A sustained fall can keep price near the lower band. [Fidelity on volatility bands](https://www.fidelity.com/learning-center/trading-investing/technical-analysis/technical-indicator-guide/bollinger-bands) |
| Have upward or downward moves dominated?       | **Relative Strength Index (RSI)** = 100 × G / (G + L), with G and L the smoothed positive changes and absolute negative changes per bar.                                                                 | With G = 3 and L = 1 the RSI is 75. Strong trends can sustain high readings. Specify smoothing and the result when both values are zero. [Fidelity on RSI](https://www.fidelity.com/learning-center/trading-investing/technical-analysis/technical-indicator-guide/rsi)                                 |
| How far has price been moving, including gaps? | **Average True Range (ATR)** smooths true range, the largest of high − low, absolute(high − previous close) and absolute(low − previous close).                                                          | With previous close 100, high 108 and low 105, true range is 8. The bar alone spans only 3. ATR is in price units and measures movement in either direction. [Fidelity on ATR](https://www.fidelity.com/learning-center/trading-investing/technical-analysis/technical-indicator-guide/atr)             |

For a reproducible Wilder-style calculation, initialise ATR with the mean of N true ranges. Then update it as ((N − 1) × previous ATR + current true range) / N. Apply the same smoothing separately to gains and losses for RSI. N close-to-close changes require N + 1 closes. EMA, RSI and ATR are research examples here. The framework studies linked below use the simple moving average and a sample standard deviation.

## Compare trend following and mean reversion

The trend rule above buys strength. The framework's **mean-reversion** rule enters when the close falls to or below the mean minus a chosen number of sample standard deviations. Once long, it holds through intermediate closes and exits at or above the moving mean. The rolling window includes the current completed close. Sample variance divides the sum of squared deviations by N − 1.

Try three closes of **102, 100, 98**. Their mean is 100 and sample standard deviation is 2. With an entry threshold of one deviation, the close at 98 triggers a long position for the next open. The trend rule on those same three observations wants zero. With the next close at **98**, the new mean is about 98.67 and the lower threshold about 97.51. There is no fresh entry, yet the existing long stays open. A subsequent close at **99** lifts the close above its new mean of 98.33 and triggers the exit. This sequence can serve as a hand-calculated test when implementing the rule. [Mean-reversion strategy](../workstreams/mean-reversion.md#strategy)

Two edge cases matter when reproducing that result. Population standard deviation would give about 1.63 for the first window, which moves the threshold. For a constant window the z-score is undefined. The framework compares prices directly and checks the exit first, so a close equal to the mean targets zero.

## Design a test before selecting parameters

1. **Write a falsifiable claim.** For example, buying unusually low closes improves net return over passive gold at the same average exposure. Specify the instrument, bar interval, trading hours, sizing, execution time and comparator.
2. **Fix the data available at each decision.** Build features from completed bars. Fit thresholds and any normalisation on training data alone. Record how missing sessions and changes of data provider affect the window.
3. **Choose a chronological test.** Select parameters on an earlier period, freeze them, then replay the next period once. Roll forward and repeat. Keep a record of every candidate tried. Repeatedly revising a rule after seeing the test years makes those years part of model selection. [Bailey et al. on backtest overfitting](https://ssrn.com/abstract=2308659)
4. **Test the economics.** Reprice the same rule with wider spreads, worse fills and applicable financing. Inspect trades per period, drawdown, exposure and results across market conditions. A gain concentrated in one year or one trade deserves a different interpretation from gains spread across independent periods.

The framework's moving-average study shows why these steps matter. The rule achieved a positive average net return across six annual folds, yet missed its predeclared criteria for benchmark outperformance and drawdown. The study reports the thresholds alongside the yearly results, so a reader can reproduce the verdict. [Walk-forward results](../workstreams/walk-forward.md#results)
