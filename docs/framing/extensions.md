# Workbenches, interfaces and plugins

[Framing index](README.md) · Version 2.0

## 12. Customisation and ecosystem openness

The project must not become a black box in which the user merely runs a command without understanding the underlying mechanisms.

Users must be able to master, modify, experiment with and optimise their trading environment.

### Usage levels

| User profile | Capabilities |
| --- | --- |
| Standard | Use of preconfigured strategies |
| Advanced | Changing parameters and rules |
| Experimenter | Creation, training and optimisation |
| Developer | Development of plugins and extensions |

### Strategy Workbench

Users will be able to customise:

- Technical indicators.
- Time horizons.
- Buy and sell conditions.
- Abstention rules.
- Variables used by the models.
- Model selection and weighting.
- Training parameters.
- Market filters.
- Risk management policies.
- Optimisation objective functions.

Each configuration can be tested independently, compared and versioned.

### Model Workbench

Users will notably be able to select a pretrained model, import their data, define their hyperparameters, choose a fine-tuning method and configure their training environment.

Notebooks compatible with platforms such as Google Colab could be generated to ease remote experiments.

## 13. Extensibility and plugin development

The project will offer a modular architecture together with a Python SDK.

Users will be able to develop their own extensions without modifying the core of the engine.

Planned plugin categories:

- Trading strategies.
- Technical indicators.
- Machine learning models.
- Artificial intelligence providers.
- Data providers.
- Broker connectors.
- Risk policies.
- Optimisation algorithms.
- Analysis and reporting tools.

Extensions will use standardised and documented interfaces.

They must not be able to bypass the safety mechanisms in a live execution environment. Appropriate isolation of untrusted plugins will have to be studied.

### User interfaces

The engine will be reachable in several ways:

| Interface | Use |
| --- | --- |
| GUI | Configuration, supervision and experimentation |
| CLI | Automation and advanced use |
| REST API | Integration with external systems |
| Python SDK | Development and extension of the framework |
| Notebooks | Quantitative research and training |

All these interfaces will use a common engine and common services.
