# Functional architecture

[Framing index](README.md) · Version 2.0

Implementation · [Hexagonal layers of the framework](../workstreams/foundations.md)

## 5. Functional architecture

### Market Intelligence

Collection, normalisation and analysis of historical, financial, economic and geopolitical data.

### Intelligence Providers

Interfaces to use statistical algorithms, machine learning models, pretrained models and local or remote artificial intelligence services.

### Strategy Engine

Generation of trading signals, combination of analyses, selection of strategies and arbitration of decisions.

### Risk Manager

Independent control of trading decisions, exposure management, loss limitation and position protection.

This component will hold a veto over the decisions of the strategy engine.

### Execution Engine

Sending, modifying, tracking and cancelling orders with compatible brokers.

### Research Lab

Environment for quantitative research, experimentation, simulation and backtesting.

### Strategy Workbench

Workshop for creating, customising and optimising trading strategies.

### Model Workbench

Environment for training, fine-tuning and evaluating machine learning models.

### Model Management

Catalogue, versioning, deployment, comparison and tracking of approved models.

### Control Center

Supervision interface to configure the system, review its performance, inspect its decisions and control its operation.

### Monitoring & Audit

Event logging, performance tracking, anomaly detection and decision traceability.
