from decimal import Decimal as D

import pytest

from trading_framework.domain.risk import RiskManager

RISK = RiskManager()


@pytest.mark.parametrize(
    ("position", "quantity", "cash", "reason"),
    [
        (0, 1, D(110), None),
        (1, -1, D(0), None),
        (0, 1, D("109.99"), "insufficient cash"),
        (1, 1, D(1000), "maximum position exceeded"),
        (0, -1, D(1000), "short sale"),
        (0, D("0.66"), D(1000), None),
    ],
)
def test_veto(position, quantity, cash, reason):
    assert RISK.veto(position, quantity, D(110), cash) == reason
