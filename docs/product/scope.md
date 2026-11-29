# Market and scope

[Product](index.md)

The framework starts with one market, gold against the US dollar (XAU/USD), so that each part of the research chain can be checked on one instrument first. Other markets can follow once the chain holds.

## Data

| Data                   | Use                                 | Status                                                                       |
| ---------------------- | ----------------------------------- | ---------------------------------------------------------------------------- |
| XAU/USD prices         | Price analysis, signals, simulation | Delivered: daily bars 2019–2025 and a tick store 2020–2025 at mid price      |
| XAU/USD bid-ask spread | Execution costs                     | Delivered: spread measured in the ticks at the minute of each fill           |
| Technical indicators   | Market configurations               | Delivered for the strategies in place: moving averages, z-scores, volatility |
| DXY                    | US dollar trend                     | Planned                                                                      |
| Real interest rates    | Opportunity cost of holding gold    | Planned                                                                      |
| Inflation              | Macroeconomic context               | Planned                                                                      |
| Monetary policy        | Central bank decisions              | Planned                                                                      |
| VIX                    | Market uncertainty                  | Planned                                                                      |
| Geopolitical news      | Events at risk                      | Planned, with the optional language models                                   |
| Volumes and liquidity  | Trading dynamics                    | Planned                                                                      |
| Institutional flows    | Buying and selling pressure         | Planned                                                                      |

Every strategy judged so far reads XAU/USD prices only. Their results say nothing yet about the hybrid approach, which combines prices with macroeconomic and market context.

Tick data comes from manual JForex exports, imported with `ttf data import jforex` and pinned by a local lock. The framework ships no market data and no downloader for it.

## Horizons

| Horizon          | Status                                                                 |
| ---------------- | ---------------------------------------------------------------------- |
| Position trading | Studied: daily decisions at the open, positions held for days to weeks |
| Swing trading    | Studied with the same daily bars                                       |
| Day trading      | Planned: the minute bars of the tick store make it possible            |
| Scalping         | Possibly later, given its technical and cost constraints               |

## Instrument

The instrument actually traded, a CFD, a future or another product exposed to gold, is not decided yet. Simulations currently assume a gold CFD held without leverage: a spread, a slippage of 0.10 USD and a yearly financing charge on the position held overnight. The decision changes the costs and the financing, so it is due before the end of phase 1.

## Out of scope for now

- Markets other than XAU/USD.
- Short selling and leverage: the risk manager refuses both.
- More than one ounce of exposure in the studies.
