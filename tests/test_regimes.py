# ///////////////////////////////////////////////////////////////
# TEST_REGIMES
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Gaussian HMM regimes: fit on known regimes, filter from the past only."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import random
from datetime import date, timedelta
from decimal import Decimal
from math import exp, pi, sqrt

# Third-party
import pytest

# Local
from trading_framework.domain.market import Bar
from trading_framework.domain.regimes import (
    GaussianHmm,
    calm_regime,
    fit,
    log_returns,
)

# ///////////////////////////////////////////////////////////////
# HELPERS
# ///////////////////////////////////////////////////////////////


def regimes(seed=7):
    """300 calm returns (sd 0.5 %), 300 turbulent ones (sd 2 %), 300 calm."""
    rng = random.Random(seed)  # noqa: S311
    sds = [0.005] * 300 + [0.02] * 300 + [0.005] * 300
    return [rng.gauss(0, sd) for sd in sds]


def bars(returns, first=date(2024, 1, 1)):
    closes, price = [100.0], 100.0
    for r in returns:
        price *= exp(r)
        closes.append(price)
    return [
        Bar(first + timedelta(days=i), Decimal(str(c)), Decimal(str(c)))
        for i, c in enumerate(closes)
    ]


def normal(x, mean, variance):
    return exp(-((x - mean) ** 2) / (2 * variance)) / sqrt(2 * pi * variance)


# ///////////////////////////////////////////////////////////////
# TESTS
# ///////////////////////////////////////////////////////////////


def test_fit_recovers_the_variance_of_each_regime():
    model = fit(regimes())
    calm, turbulent = model.calm, 1 - model.calm
    assert model.variances[calm] == pytest.approx(0.005**2, rel=0.2)
    assert model.variances[turbulent] == pytest.approx(0.02**2, rel=0.2)
    # Two switches in 900 sessions: both states persist.
    assert min(model.transition[k][k] for k in range(2)) > 0.95


def test_fit_is_deterministic():
    assert fit(regimes()) == fit(regimes())


def test_predicted_is_one_filtered_step_ahead():
    model = GaussianHmm((0.5, 0.5), ((0.9, 0.1), (0.2, 0.8)), (0, 0), (1, 4))
    b = [normal(1.0, 0, 1), normal(1.0, 0, 4)]
    posterior = [0.5 * b[0] / (0.5 * b[0] + 0.5 * b[1])]
    posterior.append(1 - posterior[0])
    expected = [
        posterior[0] * 0.9 + posterior[1] * 0.2,
        posterior[0] * 0.1 + posterior[1] * 0.8,
    ]
    assert model.predicted([1.0]) == pytest.approx(expected)
    assert model.predicted([]) == [0.5, 0.5]


def test_calm_regime_holds_after_calm_sessions_only():
    returns = regimes()
    strategy = calm_regime(bars(returns))
    history = bars(returns)
    assert strategy(history[:300]) == 1  # end of the first calm stretch
    assert strategy(history[:600]) == 0  # end of the turbulent stretch
    assert strategy(history) == 1


def test_log_returns_of_the_closes():
    assert log_returns(bars([0.01, -0.02])) == pytest.approx([0.01, -0.02])


def test_fit_rejects_flat_or_short_returns():
    with pytest.raises(ValueError, match="vary"):
        fit([0.0, 0.0, 0.0])
    with pytest.raises(ValueError, match="Two returns"):
        fit([0.01])
