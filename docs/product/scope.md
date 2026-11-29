# Market and scope

[Product](index.md)

The framework starts with one market, gold against the US dollar (XAU/USD), so that each part of the research chain can be checked on one instrument first. Other markets can follow once the chain holds.

## Data

| Data                   | Use                                 | Status                                                                                                                              |
| ---------------------- | ----------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| XAU/USD prices         | Price analysis, signals, simulation | Delivered: daily bars 2019–2025 and a tick store 2020–2025 at mid price                                                             |
| XAU/USD bid-ask spread | Execution costs                     | Delivered: spread measured in the ticks at the minute of each fill                                                                  |
| Technical indicators   | Market configurations               | Delivered for the strategies in place: moving averages, z-scores, volatility                                                        |
| DXY                    | US dollar trend                     | Beta, global context only: the ECB EUR/USD reference rate stands for it; see the [macroeconomic data](../workstreams/macro-data.md) |
| Real interest rates    | Opportunity cost of holding gold    | Beta, global context only: the 10-year inflation-indexed Treasury yield                                                             |
| Inflation              | Macroeconomic context               | Planned                                                                                                                             |
| Monetary policy        | Central bank decisions              | Planned                                                                                                                             |
| VIX                    | Market uncertainty                  | Planned                                                                                                                             |
| Geopolitical news      | Events at risk                      | Planned, with the optional language models                                                                                          |
| Volumes and liquidity  | Trading dynamics                    | Planned                                                                                                                             |
| Institutional flows    | Buying and selling pressure         | Planned                                                                                                                             |

Every strategy judged so far reads XAU/USD prices only. Their results say nothing yet about the hybrid approach, which combines prices with macroeconomic and market context.

Tick data comes from manual JForex exports, imported with `ttf data import jforex` and pinned by a local lock. The framework ships no market data and no downloader for it.

## Horizons

| Horizon          | Status                                                                                                                                                                                                                                                                           |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Position trading | Studied: daily decisions at the open, positions held for days to weeks                                                                                                                                                                                                           |
| Swing trading    | Studied with the same daily bars                                                                                                                                                                                                                                                 |
| Day trading      | Confirmed on four-hour bars by the [horizons decision](../workstreams/horizons.md); hourly and 15-minute bars cost too much. Replayed by `ttf backtest` and `ttf walk-forward --horizon h4`; moving average and mean reversion [rejected](../workstreams/intraday-strategies.md) |
| Scalping         | Possibly later, given its technical and cost constraints                                                                                                                                                                                                                         |

## Instrument

The framework trades a **gold CFD**, held without leverage. The [instrument decision](../workstreams/instrument-decision.md) compared it with a physically backed gold ETC and the CME 1-ounce gold future on the costs of five archived profiles. The CFD costs 106.6 USD a year on average against 209.1 USD for the ETC, and the future has no price history before 2025. The ETC is far cheaper to hold and dearer to trade, so the decision is reopened for the profile of the first candidate for paper trading, and if short selling or leverage enter the scope.

The default costs follow IG's conditions of 29 November 2026: a yearly carry of 6.92 %, the reference rate plus 3 %, and the spread measured in the ticks, wider than IG's documented 0.30 USD, with a slippage of 0.10 USD.

## Out of scope for now

- Markets other than XAU/USD.
- Short selling and leverage: the risk manager refuses both.
- More than one ounce of exposure in the studies.
