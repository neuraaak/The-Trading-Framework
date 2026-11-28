# ///////////////////////////////////////////////////////////////
# MODELS/GRADIENT_BOOSTING - LightGBM binary classifier
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""LightGBM binary classifier, deterministic for a given seed."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from collections.abc import Sequence
from dataclasses import dataclass

# Third-party
import lightgbm as lgb
import numpy as np

# Local
from trading_framework.application.models import Predictor

# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////


@dataclass(frozen=True)
class LightGbmClassifier:
    """Binary objective; one thread and the deterministic mode make a fit repeatable."""

    seed: int
    trees: int = 200
    learning_rate: float = 0.05
    leaves: int = 7
    min_rows_per_leaf: int = 20
    row_fraction: float = 0.8
    feature_fraction: float = 0.8

    def fit(self, rows: Sequence[Sequence[float]], labels: Sequence[int]) -> Predictor:
        params = {
            "objective": "binary",
            "learning_rate": self.learning_rate,
            "num_leaves": self.leaves,
            "min_data_in_leaf": self.min_rows_per_leaf,
            "bagging_fraction": self.row_fraction,
            "bagging_freq": 1,
            "feature_fraction": self.feature_fraction,
            "seed": self.seed,
            "deterministic": True,
            "force_row_wise": True,
            "num_threads": 1,
            "verbose": -1,
        }
        data = lgb.Dataset(np.asarray(rows, dtype=float), label=np.asarray(labels))
        booster = lgb.train(params, data, num_boost_round=self.trees)

        def predict(row: Sequence[float]) -> float:
            # A dense input gives a dense array of one probability.
            probability = booster.predict(np.asarray([row], dtype=float))
            return float(np.asarray(probability, dtype=float).item())

        return predict


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["LightGbmClassifier"]
