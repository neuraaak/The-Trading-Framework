# ///////////////////////////////////////////////////////////////
# TEST_MODELS
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Model strategies: rows and labels inside the training sessions only."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from datetime import date, timedelta
from decimal import Decimal

# Local
from trading_framework.application.models import Predicted, dataset, model_selector
from trading_framework.domain.features import HISTORY, features
from trading_framework.domain.market import Bar

# ///////////////////////////////////////////////////////////////
# HELPERS
# ///////////////////////////////////////////////////////////////


def bars(opens):
    return [
        Bar(date(2024, 1, 1) + timedelta(days=i), Decimal(o), Decimal(o))
        for i, o in enumerate(opens)
    ]


class Recording:
    """Classifier predicting a rise after a rising close; it keeps what it saw."""

    def __init__(self):
        self.seen = None

    def fit(self, rows, labels):
        self.seen = (rows, labels)
        return lambda row: 0.9 if row[0] > 0 else 0.1


# ///////////////////////////////////////////////////////////////
# TESTS
# ///////////////////////////////////////////////////////////////


def test_dataset_rows_end_before_the_last_open():
    sessions = bars([100] * HISTORY + [101, 99, 102])
    rows, labels = dataset(sessions)
    # Sessions 50 and 51 have 50 previous ones and a next open; 52 has none.
    assert rows == [features(sessions[:HISTORY]), features(sessions[: HISTORY + 1])]
    assert labels == [0, 1]  # 101 -> 99 falls, 99 -> 102 rises


def test_selector_fits_on_the_training_sessions_only():
    classifier = Recording()
    training = bars([100] * HISTORY + [101, 99, 102])
    strategy = model_selector(classifier)(training)
    assert classifier.seen == dataset(training)
    assert strategy(training) == 1  # last close 102 after 99: a rise predicted
    assert strategy(training[:-1]) == 0  # last close 99 after 101: a fall


def test_threshold_is_strict():
    history = bars([100] * HISTORY)
    assert Predicted(lambda _: 0.5)(history) == 0
    assert Predicted(lambda _: 0.51)(history) == 1
