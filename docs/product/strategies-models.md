# Strategies and models

[Product](index.md)

The framework does not rely on one technique. No approach counts as better by default: each one joins a strategy only through its experimental results. The engine can run several strategies at once or select one according to the market regime, and it must be able to abstain.

## Approaches

| Approach               | Application                            | Status                                                                                     |
| ---------------------- | -------------------------------------- | ------------------------------------------------------------------------------------------ |
| Technical analysis     | Indicators, trends and signals         | In use                                                                                     |
| Trend following        | Riding trends                          | Judged: [20 moving average](../workstreams/walk-forward.md), rejected, kept as a reference |
| Mean reversion         | Returns towards a mean                 | Judged: [mean reversion](../workstreams/robustness.md), rejected, kept as a reference      |
| Machine learning       | Predictions and classifications        | Judged: [LightGBM direction](../workstreams/lightgbm-direction.md), rejected               |
| Markov models          | Market regimes                         | Judged: [hidden Markov regimes](../workstreams/hmm-regimes.md), rejected                   |
| Monte-Carlo            | Robustness and risk                    | In use in the [robustness tests](../workstreams/robustness.md)                             |
| Statistical analysis   | Probabilities, anomalies, correlations | Planned                                                                                    |
| Fundamental analysis   | Economic and monetary context          | Planned, with the macroeconomic data                                                       |
| Deep learning          | Advanced time series analysis          | Planned, phase 3                                                                           |
| Language models, NLP   | News and sentiment                     | Planned, optional, phase 3                                                                 |
| Ensemble learning      | Combining models                       | Planned                                                                                    |
| Bayesian optimisation  | Searching parameters                   | Planned                                                                                    |
| Reinforcement learning | Experimenting decision policies        | Possible later                                                                             |

A rejected family stays archived with its protocol and results. It is reopened only for a new hypothesis, never for a new parameter grid.

## Technology levels

| Level                | Technologies                  | Resources       | Status  |
| -------------------- | ----------------------------- | --------------- | ------- |
| 0 — Algorithmic      | Rules, statistics, indicators | CPU, very low   | In use  |
| 1 — Machine learning | XGBoost, LightGBM, HMM        | CPU, low        | In use  |
| 2 — Deep learning    | Chronos, TimesFM, LSTM, GRU   | CPU or GPU      | Planned |
| 3 — Generative AI    | LLM, text analysis, NLP       | Local or remote | Planned |

The algorithmic engine runs on its own. Models can be combined, disabled or replaced without touching the core. Models only provide analysis to the strategy engine: none has direct access to order execution.

## Candidate models

| Model                | Intended use                           | Status                                          |
| -------------------- | -------------------------------------- | ----------------------------------------------- |
| LightGBM             | Light machine learning                 | Adapter delivered, behind the `[ml]` extra      |
| Hidden Markov models | Market regimes                         | Delivered, two-state Gaussian, standard library |
| XGBoost              | Supervised predictions, classification | Planned                                         |
| Chronos-Bolt         | Light time series forecasts            | Planned                                         |
| Chronos-2            | Probabilistic, multivariate forecasts  | Planned                                         |
| TimesFM              | Time series forecasts                  | Planned                                         |
| LSTM, GRU            | Learning temporal behaviours           | Planned                                         |
| FinBERT              | Financial sentiment                    | Planned                                         |
| FinGPT               | Generative financial analysis          | Planned                                         |

Models may predict the gold price, the expected return, the probability of a rise or a fall, future volatility, the market regime, prediction intervals or the probability of crossing a threshold. Probabilistic predictions are preferred when they carry useful information about uncertainty.

## Training and adaptation

A user can take a pretrained model and adapt it to gold with historical data and extra variables, as far as the model allows.

| Method                | Principle                            |
| --------------------- | ------------------------------------ |
| Zero-shot             | The model as it is, without training |
| Model training        | A custom model trained from scratch  |
| Partial fine-tuning   | Adapting part of the network         |
| Full fine-tuning      | Adapting every weight                |
| LoRA                  | Training light adapters              |
| Hyperparameter tuning | Optimising hyperparameters           |
| Feature engineering   | Building analysis variables          |
| Ensemble tuning       | Optimising how models are combined   |

Every training follows the same cycle:

1. Choose the base model.
2. Collect and prepare the data.
3. Build the analysis variables.
4. Split the data in chronological order.
5. Train or fine-tune.
6. Validate on unseen data.
7. Compare with the original model and with the reference strategies.
8. Measure financial and technical performance.
9. Record the custom model.
10. Deploy it in simulation, then validate it.

Overfitting, temporal leakage and the contamination of test data during pretraining get particular attention. The two models judged so far followed steps 2 to 8. Steps 9 and 10 wait for the Model Workbench and Model Management.

## Compute profiles

| Profile     | Runs                                                 |
| ----------- | ---------------------------------------------------- |
| Minimal     | Classic algorithms and light machine learning on CPU |
| Hybrid      | Local execution, heavy computation offloaded         |
| Performance | Local CPU and GPU resources                          |

Everything delivered so far runs in the minimal profile. Training is kept apart from execution: a model trained remotely can run on a smaller machine. Remote services such as Google Colab, Kaggle, Hugging Face, Cloud Run, Modal, RunPod or a VPS are optional. Temporary environments serve research and training, never the permanent hosting of the robot. Quantisation and ONNX Runtime may reduce the needs of compatible models.

Users may share custom models or LoRA adapters when the licences allow it. Several users can then specialise one base model differently: intraday trading, swing trading, macroeconomic analysis or volatility detection.
