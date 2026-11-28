# ///////////////////////////////////////////////////////////////
# TEST_ROBUSTNESS
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Random placement of the Monte-Carlo test: same runs, no overlap, in the fold."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import random
import sys
from pathlib import Path

# Third-party
import pytest

# Experiments (experiments/ is a folder of scripts, not a package)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from robustness import holdings, placement  # noqa: E402

# ///////////////////////////////////////////////////////////////
# TESTS
# ///////////////////////////////////////////////////////////////


@pytest.mark.parametrize("seed", range(50))
def test_placement_keeps_the_runs_apart_and_inside(seed):
    rng = random.Random(seed)  # noqa: S311
    lengths = [rng.randint(1, 5) for _ in range(rng.randint(1, 6))]
    sessions = sum(lengths) + len(lengths) - 1 + rng.randint(0, 10)
    runs = placement(rng, sessions, lengths)
    assert sorted(len(run) for run in runs) == sorted(lengths)
    assert runs[0].start >= 0 and runs[-1].stop <= sessions
    assert all(b.start > a.stop for a, b in zip(runs, runs[1:], strict=False))


def test_tight_fold_has_a_single_placement():
    runs = placement(random.Random(0), 5, [2, 2])  # noqa: S311
    assert {tuple(run) for run in runs} == {(0, 1), (3, 4)}


def test_holdings_are_the_runs_of_held_sessions():
    journal = [{"target": t} for t in (0, 1, 1, 0, 1, 0, 0, 1)]
    assert holdings(journal) == [2, 1, 1]
