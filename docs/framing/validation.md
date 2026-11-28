# Validation and performance

[Framing index](README.md) · Version 2.0

## 16. Scientific and financial validation

The project will follow a progressive validation process before any live use.

| Phase | Goal |
| --- | --- |
| Research | Formulating hypotheses |
| Backtesting | Historical simulation |
| Out-of-sample Testing | Validation on unseen data |
| Walk-forward Testing | Progressive chronological validation |
| Stress Testing | Simulation of adverse conditions |
| Monte-Carlo | Analysis of robustness and uncertainty |
| Paper Trading | Real-time simulation |
| Shadow Trading | Observation of decisions |
| Demo Trading | Validation of the execution chain |
| Audit | Overall assessment of the results |
| Live Trading | Possible, controlled live use |

Simulations must account for fees, spreads, slippage, financing costs, liquidity and execution constraints.

Acceptance thresholds must be defined before validation campaigns to limit selection bias.

A profitable backtest will never, on its own, be an authorisation to go live.

## 17. Performance assessment

Strategies and models will be assessed along several dimensions.

### Financial performance

| Indicator | Goal |
| --- | --- |
| Net return | Profitability after fees |
| Maximum Drawdown | Measure of the largest loss from a peak |
| Sharpe Ratio | Risk-adjusted return |
| Sortino Ratio | Downside-risk-adjusted return |
| Profit Factor | Ratio between gains and losses |
| Expectancy | Average gain per trade |
| Win Rate | Share of winning trades |
| Stability | Regularity of performance |
| Robustness | Resistance to market changes |

### Predictive performance

- Prediction error.
- Directional accuracy.
- Calibration of probabilities.
- Quality of prediction intervals.
- Temporal stability.
- Resistance to regime changes.

### Technical performance

- CPU, RAM and GPU usage.
- Inference latency.
- Training cost.
- Cost of remote services.
- Availability.
- Recovery time after an incident.

A more complex model will only be retained if it brings measurable value compared with simpler alternatives.
