# Position sizing and performance

## Translate a price move into an account loss

Consider a hypothetical USD 5,000 account and a long gold trade. The expected entry fill is USD 2,400 per ounce. The idea calls for an exit if gold trades down to 2,390. Assume a USD 25 loss budget, an exit fill at the trigger and USD 0.50 per ounce in additional round-trip costs. These numbers illustrate the calculation.

| Calculation                                |                                 Result |
| ------------------------------------------ | -------------------------------------: |
| Planned loss per ounce                     |       2,400 − 2,390 + 0.50 = USD 10.50 |
| Size allowed by the budget                 | 25 / 10.50 = 2.38 ounces, rounded here |
| Size if the product trades in whole ounces |                 2 ounces, rounded down |
| Planned loss at that size                  |     USD 21, or 0.42% of account equity |
| Loss if the exit fills at 2,380            |             USD 41, or 0.82% of equity |

Use the contract's tradable increment and check buying power separately. Two ounces represent USD 4,800 of **notional exposure**. With USD 5,000 of equity, effective leverage is 4,800 / 5,000 = 0.96. **Margin** is collateral the provider requires to hold a leveraged position. A lower margin requirement can make a larger position affordable while each dollar of adverse price movement still costs one dollar per ounce. A provider can close a position when the account has insufficient margin. [AMF on CFDs and leverage](https://www.amf-france.org/fr/espace-epargnants/comprendre-les-produits-financiers/produits-complexes/cfd)

At portfolio level, positions can share a source of risk. Two systems each long one ounce of gold have combined exposure of two ounces during the overlap. A USD 20 gap then costs the account USD 40 before costs, even if the systems use different entry signals.

## What does a winning trade tell you?

A strategy wins six of ten trades. Each winner earns USD 4 and each loser costs USD 7 before costs. Its gross total is 6 × 4 − 4 × 7 = **−USD 4**. At USD 0.50 per round trip, its net total falls to **−USD 9**, an observed average of **−USD 0.90 per trade**. To break even at these payoffs and costs, the win rate would need to reach (7 + 0.50) / (4 + 7), about **68.2%**.

This average estimates **expectancy**, the mean net outcome per trade. Ten observations give little evidence about rare losses. Compare the number of trades, the size of the worst losses and the periods in which gains cluster before extrapolating an average.

## Read an equity curve

**Equity** includes cash and the current value of open positions. With no deposits or withdrawals, a path of USD 5,000 → 5,500 → 4,400 → 5,060 ends up **1.2%**. Its maximum observed **drawdown**, the largest fall from a prior peak, is **20%** (5,500 to 4,400). Recovering from that trough to the peak requires a **25%** gain. If those values are daily closes, larger intraday losses could be hidden.

When reading a study, use the measures together:

- **Net return and costs.** Inspect turnover, the amount traded over the period. Frequent changes of position can turn a small gross gain into a net loss.
- **Exposure and benchmark.** A strategy holding little gold during a decline can outperform someone holding a full ounce simply by spending time in cash. Compare it with a passive position at the same average exposure as well as with one full ounce.
- **Volatility and Sharpe ratio.** Volatility measures the dispersion of periodic returns. Sharpe divides mean excess return over a reference rate by its standard deviation over the same interval. Check the sampling interval, reference rate and annualisation convention. A few unusually calm months can produce a high estimate.
- **Drawdown and recovery.** Check how deep the worst loss was and how long equity stayed below the previous peak. Two strategies with identical end values can impose very different losses along the way.

The framework's 2025 mean-reversion test illustrates the benchmark choice. Its **1.63%** return trailed the one-ounce reference (**30.42%**) and exceeded the equal-exposure reference (**0.59%**). That **1.04 percentage-point** gap came from just **two round trips**. Read the other years and the higher-cost scenario before judging persistence. [Mean-reversion results](../workstreams/mean-reversion.md#results) · [Framework metric conventions](../workstreams/metrics.md)
