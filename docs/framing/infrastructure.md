# Infrastructure and technologies

[Framing index](README.md) · Version 2.0

## 9. Local and remote infrastructure

The project must run on different hardware configurations, without requiring a GPU.

### Execution profiles

| Profile | Operation |
| --- | --- |
| Minimal | Classic algorithms and light ML on CPU |
| Hybrid | Local execution with complex computations offloaded |
| Performance | Local use of advanced CPU and GPU resources |

Model training will be decoupled from model execution.

A user will be able to train a model on remote infrastructure, then import it and run it on a machine with more limited resources.

### Planned services

| Service | Use |
| --- | --- |
| Google Colab | Training and experimentation |
| Kaggle Notebooks | Research and training |
| Hugging Face | Catalogue, distribution and hosting of models |
| Hugging Face Endpoints | Remote inference |
| Google Cloud Run | Hosting of inference services |
| Modal | On-demand compute and inference |
| RunPod | Remote GPU resources |
| VPS | Hosting of lightweight components |
| Personal computer | Local execution |

Temporary environments such as Google Colab will mainly serve research and training, not the permanent hosting of the robot.

Optimisation techniques such as quantisation and ONNX Runtime could be studied to reduce the hardware needs of compatible models.

Using the cloud will remain optional and its costs must stay under control.

## 20. Candidate technologies

| Area | Candidate technologies |
| --- | --- |
| Main language | Python |
| Data processing | Polars, NumPy, Pandas |
| Machine Learning | XGBoost, LightGBM, Scikit-learn |
| Deep Learning | PyTorch, Chronos, TimesFM |
| Fine-tuning | LoRA, PEFT depending on compatibility |
| Optimisation | Optuna |
| Optimised inference | ONNX Runtime |
| Explainability | SHAP |
| Historical storage | Parquet, DuckDB |
| Operational database | PostgreSQL |
| Backtesting | VectorBT, NautilusTrader |
| Model management | MLflow |
| API | FastAPI |
| CLI | Typer |
| Graphical interface | React, Plotly |
| Deployment | Docker |
| Remote research | Google Colab, Kaggle |

These technologies are working leads. Their final selection will depend on needs, benchmarks and technical constraints.
