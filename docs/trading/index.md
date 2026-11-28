# Markets, orders and execution

Suppose gold rises by USD 2 per ounce between the moment you buy and the moment you sell. How much do you earn? You need three more pieces of information to answer that question: what you traded, how much you held and the prices at which your orders actually filled.

## Identify the instrument

XAU/USD quotes gold in US dollars per troy ounce. A **long** position gains when the price rises. A **short** position gains when it falls and loses when it rises. The symbol tells you the direction and unit of the quote. The contract tells you what one order buys.

| Instrument                         | What the buyer holds                                       | Detail that changes the calculation                            |
| ---------------------------------- | ---------------------------------------------------------- | -------------------------------------------------------------- |
| Physical gold                      | Ownership of a quantity of metal                           | Dealer spread, storage and delivery costs                      |
| Gold contract for difference (CFD) | A contract with a provider that settles price differences  | Ounces per lot, provider quotes and overnight financing        |
| Gold futures                       | An exchange-traded contract for a specified delivery month | Contract multiplier, minimum price increment (tick) and expiry |

For example, if a contract represents 100 ounces and its tick is USD 0.10 per ounce, one tick changes its value by USD 10. The framework's one-ounce research position would gain or lose USD 0.10 on that move. Check the multiplier before comparing results across products. [CME Group on tick value](https://www.cmegroup.com/education/courses/introduction-to-futures/calculating-futures-contract-profit-or-loss) · [AMF on CFDs](https://www.amf-france.org/fr/espace-epargnants/comprendre-les-produits-financiers/produits-complexes/cfd)

## Follow one ounce from quote to cash

The **bid** is the price available to a seller, the **ask** the price available to a buyer. Their difference is the **spread**. A chart may show their midpoint, called the **mid**. In this illustrative trade, the displayed sizes cover one ounce. [SEC on bid and ask](https://www.investor.gov/introduction-investing/investing-basics/glossary/ask-price)

| Event                    |      Bid |      Ask |      Mid | Fill for one ounce |
| ------------------------ | -------: | -------: | -------: | -----------------: |
| Buy at the opening quote | 2,399.80 | 2,400.20 | 2,400.00 |           2,400.30 |
| Sell later that day      | 2,401.80 | 2,402.20 | 2,402.00 |           2,401.70 |

The mid rose by USD 2.00. Crossing the spread cost USD 0.20 on each side relative to the mid. Each fill was also USD 0.10 worse than its displayed side, an example of adverse **slippage**. The two fills give a gain of **USD 1.40**. With an illustrative commission of USD 0.10 per fill, the **net gain is USD 1.20**. If you start the calculation from fill prices, the spread and slippage are already included. A position held overnight may also incur financing under the contract terms. [Framework CFD cost assumptions](../workstreams/cfd-costs.md)

## Choose what an order controls

| Order       | Example for one ounce                               | What can happen                                                                                                 |
| ----------- | --------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| Market      | Buy at the available ask                            | The quote can move before execution. A larger order can consume liquidity at several prices.                    |
| Limit       | Buy at 2,398 or lower                               | You control the maximum purchase price. A brief touch can leave your order unfilled if other buyers are ahead.  |
| Stop market | Sell an existing long if the stop at 2,390 triggers | The triggered order seeks an available buyer. If the next bid is 2,385, the loss can exceed the planned amount. |

Trigger prices, trading hours and available order types depend on the venue or provider. Low liquidity means less quantity available near the quoted price. That matters around a session reopening, when a single fill can differ substantially from the last close. [SEC guide to order types](https://www.investor.gov/introduction-investing/investing-basics/how-stock-markets-work/types-orders)

## Read a price bar

A candle summarises a time interval with its first price (**open**), highest price, lowest price and last price (**close**), abbreviated OHLC. Record the quote side, time zone and interval with the data. A daily mid-price candle and a stream of executable bid and ask quotes answer different questions.

Suppose a long position starts the day with a sell stop at 98 and a take-profit limit at 104. The daily bar opens at 100, reaches a high of 105 and a low of 97, and closes at 102. **Which exit happened first?** Both paths fit the candle. A test that needs the sequence must use finer observations or report how its assumed ordering affects the result. Even tick quotes leave uncertainty about actual fills. [Framework tick-data guide](../guides/jforex-tick-data.md)

Continue with [position sizing and performance](risk-and-performance.md) to translate price movements into account risk.
