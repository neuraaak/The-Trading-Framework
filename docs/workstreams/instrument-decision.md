# Instrument decision

Previous in the foundations · [Hidden Markov regimes](hmm-regimes.md)

Every workstream so far simulates a gold CFD, an [assumption](cfd-costs.md#instrument-assumption) set before any broker was chosen. This workstream closes the first open item of [phase 1](../product/roadmap.md#phase-1-foundations): it chooses the instrument the framework trades. The candidates, the criteria and the decision rule below were fixed on 29 November 2026, before any broker condition was collected.

## Scope

The decision covers the current scope of the [product](../product/scope.md): long positions only, without leverage, one ounce at most, 5,000 USD of capital, decisions on daily bars. It is reopened if short selling or leverage enter the scope, since a CFD would then gain an advantage that this comparison does not count.

## Candidates

| #   | Instrument                                                        | Exposure                                                       |
| --- | ----------------------------------------------------------------- | -------------------------------------------------------------- |
| C1  | Gold CFD on XAU/USD                                               | Spot price, overnight financing charged on the position        |
| C2  | Physically backed gold ETC with a USD line on a European exchange | Spot price less a yearly management fee, during exchange hours |
| C3  | The smallest CME gold future listed                               | Futures price, with expiries and rolls                         |

For C2, the product kept is the physically backed ETC of lowest yearly fee with a USD line, so that no currency conversion enters the comparison. Gold futures of 10 ounces or more need about 40,000 USD of notional at 2025 prices: they fail E2 by construction, whatever their costs.

## Eliminatory criteria

A candidate stays in the comparison only if it meets all three.

| #   | Criterion             | Met when                                                                                                                                                                                       |
| --- | --------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| E1  | Access                | At least one [candidate broker](../product/execution.md#brokers) offers it to a retail client resident in France, with an official API usable from Python and a demonstration or paper account |
| E2  | Size without leverage | A position of one ounce, or of the nearest whole number of units, has a notional below 5,000 USD at the highest close of 2025 and needs no borrowing                                           |
| E3  | Replayable            | Its prices over 2020–2025 follow from the tick store by a deterministic, documented adjustment, or from a data source the framework already reads                                              |

E3 keeps the decision verifiable on the data the framework holds. A future depends on a basis and on rolls that the spot ticks do not contain: without a history of its own prices, C3 fails E3.

## Cost measurement

Each remaining candidate takes the conditions of its cheapest eligible broker. Those conditions are public fee pages, copied with their address and the date they were read into `experiments/instrument_conditions.toml`. They are conditions on that date, not a promise of future costs.

| Cost          | Model                                                                                                                                      |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| Spread        | The broker's documented typical spread for C1; the measured tick spread when the broker gives none; for C2, its documented exchange spread |
| Slippage      | 0.10 USD an ounce per execution, unchanged                                                                                                 |
| Commission    | The broker's commission for one order of one ounce, minimum charge included, as USD an ounce                                               |
| Carry         | C1: the documented yearly rate on a long position; C2: the yearly management fee. Both as the `annual_financing` of the cost model         |
| Cash interest | The documented rate for a 5,000 USD balance, on the cash not invested, counted outside the simulator                                       |

The profiles are the test folds from 2020 to 2025 of the archived campaigns, at their archived selections: buy-and-hold of one ounce, the [20 moving average](walk-forward.md), [mean reversion](mean-reversion.md), the [LightGBM model](lightgbm-direction.md) and the [calm regime](hmm-regimes.md). They range from 1 to about 60 round trips a year, so the comparison does not favour one trading frequency. Each profile is replayed with the cost model of each candidate. For C2, each order fills at the minute the exchange opens on the session of the decision, read from the tick store.

## Decision rule

1. The candidate of lowest mean yearly cost in USD, over the five profiles and six years, with equal weights, becomes the instrument of the framework.
2. When two candidates are within 20 USD a year of each other, the simpler one to model wins, in this order: C1, C2, C3.
3. When no candidate meets E1 to E3, the CFD assumption stays, and the workstream records which criterion each candidate missed.

The return of each profile at each candidate's fill times is reported, but it is not part of the rule: it measures the effect of the trading hours, not a cost.

Decided in advance: the chosen instrument's cost model becomes the default of the following workstreams. The archived experiments keep their CFD costs and are not replayed. The broker itself is chosen in [phase 5](../product/roadmap.md#phase-5-broker-integration), among those that offer the chosen instrument.

## Reproduction

`experiments/instrument_decision.py` reads the conditions, replays the profiles with each candidate's costs, prints the criteria, the yearly costs and the decision.

## Results

**Decision: the gold CFD (C1), at IG's conditions, by rule 1.** C1 and C2 meet E1 to E3. C3 fails E3: the CME 1-ounce gold future was listed in January 2025, so no price history exists for 2020 to 2024. Full output: [instrument-decision.json](instrument-decision.json). Conditions and their sources: [instrument_conditions.toml](https://github.com/neuraaak/the-trading-framework/blob/main/experiments/instrument_conditions.toml).

| Broker | Candidate | Spread   | Commission an order | Yearly carry |
| ------ | --------- | -------- | ------------------- | ------------ |
| IG     | C1        | 0.30 USD | none                | 6.92 %       |
| IBKR   | C1        | measured | 0.015 %, ≥ 2 USD    | 6.42 %       |
| IBKR   | C2        | 0.02 %   | 0.05 %, ≥ 4 USD     | 0.12 % (fee) |

The CFD carry is the 30-day average SOFR of 12 November 2026, 3.92 %, plus the broker's markup. No broker pays interest on a 5,000 USD balance. The highest close of 2025, 4,533.62 USD, keeps one ounce within the capital.

Mean yearly cost in USD, 2020 to 2025:

| Profile           |    IG CFD |  IBKR CFD |  IBKR ETC |
| ----------------- | --------: | --------: | --------: |
| Buy-and-hold      |     151.5 |     145.2 |      12.2 |
| 20 moving average |     103.9 |     172.4 |     164.1 |
| Mean reversion    |      27.0 |      44.0 |      41.4 |
| LightGBM          |     120.0 |     370.8 |     557.3 |
| Calm regime       |     130.5 |     246.3 |     270.7 |
| **Mean**          | **106.6** | **195.7** | **209.1** |

C1 takes its cheaper broker, IG, at 106.6 USD a year, against 209.1 USD for C2.

## Reading

- **The ETC is cheap to hold and expensive to trade.** Held all year, one ounce costs 12 USD in ETC against about 150 USD in CFD. Each execution costs about 4.6 USD in ETC, mostly the 4 USD minimum commission, against 0.25 USD at IG. The ETC only wins buy-and-hold; every profile that trades costs less in CFD.
- **The margin depends on two uncertain conditions.** IBKR's pages refused automated reading, so its ETC commission comes from a third-party post, and IG's French pages give no gold spread. Two checks outside the protocol, which leave the decision unchanged: at IBKR's tiered minimum of 1.70 USD, the ETC costs 106.7 USD a year, within 20 USD of the CFD, and rule 2 keeps the CFD as the simpler model; at the measured tick spread instead of 0.30 USD, the IG CFD costs 112.6 USD, and rule 2 again keeps it. The decision holds, but by simplicity as much as by cost.
- **Trading hours move the returns, not only the costs.** In ETC, orders fill at the London open and close instead of the UTC session. The returns of the profiles shift accordingly, for example +9.03 % a year for buy-and-hold against +6.26 % in CFD, mostly from the carry.
- **Decision applied:** the gold CFD stays the instrument of the framework, now on documented conditions. A strategy that holds gold most of the time with few trades would cost far less in ETC: the decision is reopened for the profile of the first candidate for paper trading, and if short selling or leverage enter the scope.
