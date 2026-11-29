# ///////////////////////////////////////////////////////////////
# APPLICATION/MODELS - Strategies driven by a classifier fitted on past sessions
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Strategies driven by a classifier fitted on the training sessions only.

The model gives a probability to the strategy, which decides the position; it
never reaches the broker (docs/product/strategies-models.md).
"""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol

# Local
from trading_framework.application.walk_forward import Selector
from trading_framework.domain.features import HISTORY, features
from trading_framework.domain.market import Bar

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

# Probability of a rise, from the variables of one session.
type Predictor = Callable[[Sequence[float]], float]


# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////


class Classifier(Protocol):
    def fit(self, rows: Sequence[Sequence[float]], labels: Sequence[int]) -> Predictor:
        """A predictor fitted on `rows`, labelled 1 for a rise and 0 otherwise."""
        ...


@dataclass(frozen=True)
class Predicted:
    """One ounce when the predicted probability of a rise exceeds `threshold`."""

    predict: Predictor
    threshold: float = 0.5

    def __call__(self, history: Sequence[Bar]) -> int:
        return int(self.predict(features(history)) > self.threshold)


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def dataset(bars: Sequence[Bar]) -> tuple[list[list[float]], list[int]]:
    """One row per session with all its variables and a next open in `bars`.

    The row of session i reads `bars[:i]`; its label compares the open of
    session i + 1 with that of session i, the move of one ounce held between
    them.
    """
    rows, labels = [], []
    for i in range(HISTORY, len(bars) - 1):
        rows.append(features(bars[:i]))
        labels.append(int(bars[i + 1].open > bars[i].open))
    return rows, labels


def model_selector(classifier: Classifier, threshold: float = 0.5) -> Selector:
    """Fit `classifier` on the training sessions, then trade its predictions."""

    def select(training: Sequence[Bar]) -> Predicted:
        rows, labels = dataset(training)
        return Predicted(classifier.fit(rows, labels), threshold)

    return select


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["Classifier", "Predicted", "Predictor", "dataset", "model_selector"]
