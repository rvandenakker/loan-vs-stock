import pandas as pd
import pytest

from loan_vs_stock.simulate import grow_one_month, simulate_loan, simulate_portfolio


def test_duo_example_one_year():
    # DUO's own example: 10,000 at 2.70% for 12 months -> 10,270.00
    debt = 10_000
    for _ in range(12):
        debt = grow_one_month(debt, 0, 0.027)
    assert debt == pytest.approx(10_270)


def test_equal_rates_give_zero_net():
    # If the stock return equals the loan rate every year, portfolio and debt must be equal
    rate = 0.027
    returns = pd.DataFrame({"SP500": [rate] * 10}, index=range(2000, 2010))

    debt, _ = simulate_loan(0, 1200, 5, rate, 5)
    value, _ = simulate_portfolio(0, 1200, 5, returns, 2000, 5)

    assert value - debt == pytest.approx(0)


def test_missing_year_raises():
    # Asking for a year that isn't in the data must crash, not silently give a number
    returns = pd.DataFrame({"SP500": [0.1] * 3}, index=range(2000, 2003))
    with pytest.raises(KeyError):
        simulate_portfolio(0, 1200, 5, returns, 2000, 0)
