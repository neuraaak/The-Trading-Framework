# ///////////////////////////////////////////////////////////////
# DOMAIN/REGIMES - Market regimes from a Gaussian hidden Markov model
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Market regimes from a two-state Gaussian hidden Markov model of daily returns.

The model is fitted by Baum-Welch from a deterministic start, so it needs no
seed. A strategy only reads the filtered probabilities: the forward pass over
the closed sessions, projected one session ahead, never the smoothed ones.
"""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from collections.abc import Sequence
from dataclasses import dataclass
from math import exp, log, pi, sqrt
from statistics import fmean, pvariance

# Local
from trading_framework.domain.market import Bar

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

STAY = 0.95  # starting probability of staying in a state
ITERATIONS = 1_000
TOLERANCE = 1e-6  # smallest log-likelihood gain of one iteration
FLOOR = 1e-6  # smallest state variance, as a share of the sample variance


# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////


@dataclass(frozen=True)
class GaussianHmm:
    """Two hidden states, each drawing its returns from its own normal law."""

    initial: tuple[float, float]
    transition: tuple[tuple[float, float], tuple[float, float]]
    means: tuple[float, float]
    variances: tuple[float, float]

    @property
    def calm(self) -> int:
        """The state of lower variance."""
        return min(range(2), key=lambda k: self.variances[k])

    def densities(self, x: float) -> list[float]:
        return [
            exp(-((x - m) ** 2) / (2 * v)) / sqrt(2 * pi * v)
            for m, v in zip(self.means, self.variances, strict=True)
        ]

    def step(self, posterior: Sequence[float]) -> list[float]:
        """State probabilities one session after `posterior`."""
        return [
            sum(posterior[j] * self.transition[j][k] for j in range(2))
            for k in range(2)
        ]

    def predicted(self, returns: Sequence[float]) -> list[float]:
        """State probabilities of the session after `returns`, from them alone."""
        prior = list(self.initial)
        for x in returns:
            joint = [p * b for p, b in zip(prior, self.densities(x), strict=True)]
            total = sum(joint)
            prior = self.step([j / total for j in joint])
        return prior


@dataclass(frozen=True)
class CalmRegime:
    """One ounce when the next session is more likely in the calm state."""

    model: GaussianHmm

    def __call__(self, history: Sequence[Bar]) -> int:
        return int(self.model.predicted(log_returns(history))[self.model.calm] > 0.5)


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def log_returns(history: Sequence[Bar]) -> list[float]:
    """Close-to-close log returns of the closed sessions."""
    closes = [float(bar.close) for bar in history]
    return [log(b / a) for a, b in zip(closes, closes[1:], strict=False)]


def fit(returns: Sequence[float]) -> GaussianHmm:
    """Baum-Welch from equal means and variances of half and twice the sample's."""
    n = len(returns)
    if n < 2:
        raise ValueError("Two returns at least are required")
    mean, variance = fmean(returns), pvariance(returns)
    if not variance:
        raise ValueError("The returns do not vary")
    model = GaussianHmm(
        (0.5, 0.5),
        ((STAY, 1 - STAY), (1 - STAY, STAY)),
        (mean, mean),
        (variance / 2, variance * 2),
    )
    previous = None
    for _ in range(ITERATIONS):
        # Scaled forward pass: alpha[t] sums to 1, scale[t] is its normaliser.
        b = [model.densities(x) for x in returns]
        alpha, scale, prior = [], [], list(model.initial)
        for t in range(n):
            joint = [prior[k] * b[t][k] for k in range(2)]
            scale.append(sum(joint))
            alpha.append([j / scale[t] for j in joint])
            prior = model.step(alpha[t])
        likelihood = sum(log(c) for c in scale)
        if previous is not None and likelihood - previous < TOLERANCE:
            break
        previous = likelihood
        beta = [[1.0, 1.0] for _ in range(n)]
        for t in range(n - 2, -1, -1):
            beta[t] = [
                sum(
                    model.transition[j][k] * b[t + 1][k] * beta[t + 1][k]
                    for k in range(2)
                )
                / scale[t + 1]
                for j in range(2)
            ]
        gamma = [
            [a * c for a, c in zip(alpha[t], beta[t], strict=True)] for t in range(n)
        ]
        xi = [[0.0, 0.0], [0.0, 0.0]]
        for t in range(n - 1):
            for j in range(2):
                for k in range(2):
                    xi[j][k] += (
                        alpha[t][j]
                        * model.transition[j][k]
                        * b[t + 1][k]
                        * beta[t + 1][k]
                        / scale[t + 1]
                    )
        weights = [sum(g[k] for g in gamma) for k in range(2)]
        means = [
            sum(g[k] * x for g, x in zip(gamma, returns, strict=True)) / weights[k]
            for k in range(2)
        ]
        variances = [
            max(
                sum(
                    g[k] * (x - means[k]) ** 2
                    for g, x in zip(gamma, returns, strict=True)
                )
                / weights[k],
                variance * FLOOR,
            )
            for k in range(2)
        ]
        stays = [sum(row) for row in xi]
        model = GaussianHmm(
            (gamma[0][0], gamma[0][1]),
            (
                (xi[0][0] / stays[0], xi[0][1] / stays[0]),
                (xi[1][0] / stays[1], xi[1][1] / stays[1]),
            ),
            (means[0], means[1]),
            (variances[0], variances[1]),
        )
    return model


def calm_regime(training: Sequence[Bar]) -> CalmRegime:
    """Selector: the model fitted on the training returns, traded in its calm state."""
    return CalmRegime(fit(log_returns(training)))


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["CalmRegime", "GaussianHmm", "calm_regime", "fit", "log_returns"]
