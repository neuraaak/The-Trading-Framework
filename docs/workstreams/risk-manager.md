# Risk manager

Previous in the foundations · [Instrument decision](instrument-decision.md)

Until this workstream, the risk manager could only refuse an order: a short sale, a position above the maximum, or a purchase the cash cannot pay. It now also forces exits. Stop-loss and take-profit protect each position, a drawdown limit engages the kill switch, and the kill switch can be engaged by hand. This closes the risk item of [phase 1](../product/roadmap.md#phase-1-foundations).

## Rules

| Limit       | Breached when                                                  | Effect                                                                     |
| ----------- | -------------------------------------------------------------- | -------------------------------------------------------------------------- |
| Stop-loss   | A close at or below the entry price × (1 − limit)              | Exit at the next open, then no entry until the strategy targets 0 once     |
| Take-profit | A close at or above the entry price × (1 + limit)              | Exit at the next open, then no entry until the strategy targets 0 once     |
| Drawdown    | An account value at a close at or below its peak × (1 − limit) | Kill switch: exit at the next open, then no entry until the end of the run |
| Kill switch | Engaged by hand before the run                                 | No entry for the whole run                                                 |

The entry price is the fill of the last purchase, costs included. The peak starts at the initial capital and follows the account value at each close. When a stop and the drawdown limit are breached on the same close, the kill switch prevails.

The limits read the closed sessions only, like the strategies: a breach seen at a close acts at the next open, so the exit price can be beyond the limit after a gap. A stop held by a broker would act during the session; it comes with the broker connectors of [phase 5](../product/roadmap.md#phase-5-broker-integration). Every limit is off by default, so the archived experiments replay unchanged.

A reset after a stop needs no parameter: the stop does not buy back on the signal it just cut. In a real run, only a human would lift the kill switch, following the Risk First principle of the [product](../product/principles.md#safety-first).

## Design

`RiskManager` of `trading_framework.domain.risk` holds the limits and keeps its veto. Its `guard(capital)` follows them over one run: before each open, it gives the target allowed and the reason when it differs from the strategy's; after the open and at each close, it records the entry and checks the limits. The guard reads prices and values only, so the risk manager still imports no strategy, portfolio or metric code.

The decision journal keeps the strategy's target. A line where the limits change it carries `risk`, the reason, and the order it triggers carries the same reason.

## Command line

`ttf backtest` takes `--stop-loss`, `--take-profit` and `--max-drawdown`, each as a share: `--stop-loss 0.03` exits after a close 3 % below the entry. The limits apply to the strategy, never to the buy-and-hold reference, and `--journal` shows their reasons. `ttf walk-forward` does not take them yet: a stop changes the strategy, and judging it needs its own protocol.

## Control cases

The tests replay hand-computable cases at mid price, without costs.

| Case           | Closes                       | Limit         | Result                                                                                                     |
| -------------- | ---------------------------- | ------------- | ---------------------------------------------------------------------------------------------------------- |
| Stop-loss      | 100, 100, 94, 93, 95, 96, 97 | 5 %           | Bought at 100, sold at the open of 93; blocked while the strategy wants one ounce, free after it targets 0 |
| Take-profit    | 100, 100, 110, 111           | 10 %          | Bought at 100, sold at 111                                                                                 |
| Below the stop | 100, 100, 95.01, 96          | 5 %           | Kept: 95.01 is above 95                                                                                    |
| Drawdown       | 100, 100, 80, 79, 90, 100    | 10 %, 200 USD | The close of 80 leaves 180 USD, 10 % below the peak: sold at 79, flat to the end                           |
| Kill switch    | 100, 100, 101                | engaged       | No purchase                                                                                                |
