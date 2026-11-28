# AI and candidate models

[Framing index](README.md) · Version 2.0

## 6. Artificial intelligence and technological independence

Artificial intelligence will be a complementary tool and not a mandatory dependency.

The system can operate at four technological levels.

| Level | Technologies | Resources |
| --- | --- | --- |
| 0 — Algorithmic | Rules, statistics, indicators | CPU, very low |
| 1 — Machine Learning | XGBoost, LightGBM, HMM | CPU, low |
| 2 — Deep Learning | Chronos, TimesFM, LSTM, GRU | CPU or GPU |
| 3 — Generative AI | LLM, text analysis, NLP | Local or remote |

The classic algorithmic engine must be able to run independently of the other levels.

The architecture will make it possible to combine several models, disable them or replace them without modifying the core of the system.

A strategy without artificial intelligence can be as legitimate as a strategy based on advanced models.

## 7. Models specialised in time series

The project will notably study Time Series Foundation Models (TSFM), pretrained models specialised in time series analysis and forecasting.

| Model | Intended use |
| --- | --- |
| XGBoost | Supervised predictions and classification |
| LightGBM | Light machine learning |
| Hidden Markov Models | Identification of market regimes |
| Chronos-Bolt | Light time series forecasts |
| Chronos-2 | Probabilistic and multivariate forecasts |
| TimesFM | Time series forecasts |
| LSTM / GRU | Learning temporal behaviours |
| FinBERT | Financial sentiment analysis |
| FinGPT | Generative financial analysis |

These models may notably try to predict:

- The evolution of the gold price.
- The expected return.
- The probability of a rise or a fall.
- Future volatility.
- The market regime.
- Prediction intervals.
- The probability of crossing certain thresholds.

Probabilistic predictions will be preferred when they carry relevant information about uncertainty.

Models will provide analysis inputs to the strategy engine, without direct access to order execution.
