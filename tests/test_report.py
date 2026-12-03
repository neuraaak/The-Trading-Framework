# ///////////////////////////////////////////////////////////////
# TEST_REPORT - Static HTML report of a backtest
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Static HTML report of a `ttf backtest --json` output."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library

# Third-party
import pytest

# Local
from trading_framework.cli import METRICS
from trading_framework.infrastructure.reports.backtest import (
    backtest_report,
    is_backtest,
)

# ///////////////////////////////////////////////////////////////
# HELPERS
# ///////////////////////////////////////////////////////////////


def line(day, close, position, value, order=None, **extra):
    return {
        "date": day,
        "target": position,
        "order": order or {"action": "hold"},
        "close": close,
        "position": position,
        "value": value,
        **extra,
    }


def output(journal=None):
    metrics = {"return_pct": "-1.5", "trades": 1, "sharpe": None}
    report = {
        "strategy": "<script>alert(1)</script>",
        "parameters": {"window": 5},
        "period": {"from": "2024-01-02", "to": "2024-01-04", "sessions": 3},
        "costs": {
            "spread": "measured",
            "slippage": "0.1",
            "annual_financing": "0.0692",
        },
        "horizon": "d1",
        "capital": "5000.0",
        "risk_limits": {"stop_loss": "0.01"},
        "strategy_metrics": metrics,
        "one_ounce_metrics": {**metrics, "return_pct": "2"},
    }
    return report | ({"journal": journal} if journal else {})


# ///////////////////////////////////////////////////////////////
# TESTS
# ///////////////////////////////////////////////////////////////


def test_report_escapes_the_output_and_reads_its_settings():
    page = backtest_report(output(), METRICS)
    assert "<script>" not in page
    assert "&lt;script&gt;" in page
    assert "stop loss 1.0%" in page
    assert "financing 6.92%" in page
    assert '<td class="num neg">-1.50 %</td>' in page
    assert '<td class="num pos">2.00 %</td>' in page
    assert "<svg" not in page  # no journal, no curves
    assert "--journal" in page


def test_report_draws_the_curves_and_lists_the_decisions():
    buy = {"action": "buy", "price": "101.25"}
    sell = {"action": "sell", "price": "99", "reason": "stop-loss"}
    journal = [
        line("2024-01-02", "100", 0, "5000"),
        line("2024-01-03", "101", 1, "5001", buy),
        line("2024-01-04", "99", 0, "4980", sell),
    ]
    page = backtest_report(output(journal), METRICS)
    assert page.count("<svg") == 3
    assert page.count('class="band"') == 1
    assert '<path class="buy"' in page and '<path class="sell"' in page
    assert "<td>stop-loss</td>" in page
    assert page.count('<td class="buy">') == page.count('<td class="sell">') == 1


def test_report_marks_a_liquidation():
    liquidation = {"action": "sell", "price": "99"}
    journal = [
        line("2024-01-02", "100", 1, "5000"),
        line("2024-01-03", "99", 0, "4990", liquidation=liquidation),
    ]
    page = backtest_report(output(journal), METRICS)
    assert '<path class="liquidation"' in page


@pytest.mark.parametrize("report", [[], {"strategy": "x"}, output()])
def test_is_backtest_checks_the_shape(report):
    assert is_backtest(report) == (report == output())
