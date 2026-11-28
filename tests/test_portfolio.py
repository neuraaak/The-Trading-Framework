# ///////////////////////////////////////////////////////////////
# TEST_PORTFOLIO
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from decimal import Decimal as D

# Local
from trading_framework.domain.portfolio import Portfolio

# ///////////////////////////////////////////////////////////////
# TESTS
# ///////////////////////////////////////////////////////////////


def test_move_to_keeps_the_target_as_given():
    portfolio = Portfolio(D(1000))
    portfolio.move_to(D("0.66"), D(100))
    portfolio.move_to(0, D(110))
    assert (portfolio.position, portfolio.cash) == (0, D("1006.60"))


def test_value_marks_the_position_to_price():
    portfolio = Portfolio(D(40), 1)
    portfolio.charge(D("0.5"))
    assert portfolio.value(D(110)) == D("149.5")
