# Training and adaptation

[Framing index](README.md) · Version 2.0

## 8. Model training and fine-tuning

The project will natively support training and customising models.

Users will be able to take a pretrained model, then adapt it to the characteristics of the gold market from historical data and additional variables.

### Planned methods

| Method | Principle |
| --- | --- |
| Zero-shot | Using the model without extra training |
| Model Training | Training a custom model |
| Partial Fine-tuning | Adapting part of the neural network |
| Full Fine-tuning | Adapting all the weights |
| LoRA | Training lightweight adapters |
| Hyperparameter Tuning | Optimising hyperparameters |
| Feature Engineering | Building analysis variables |
| Ensemble Tuning | Optimising the combination of models |

The availability of these methods will depend on the capabilities of each model.

### Training cycle

1. Selection of the base model.
2. Collection and preparation of the data.
3. Construction of the analysis variables.
4. Chronological split of the data.
5. Training or fine-tuning.
6. Validation on unseen data.
7. Comparison with the original model.
8. Assessment of financial and technical performance.
9. Registration of the custom model.
10. Deployment in simulation, then validation.

Particular attention will be paid to overfitting, temporal data leakage and the possible contamination of test data during model pretraining.

### Community customisation

When models and their licences allow it, users will be able to share their custom models or their LoRA adapters.

Several users could thus start from the same base model and develop different specialisations: intraday trading, swing trading, macroeconomic analysis or volatility detection.
