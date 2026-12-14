import numpy as np

from loan_vs_stock.montecarlo import make_random_returns, simulate_paths
from loan_vs_stock.simulate import simulate_loan


def test_no_risk_same_rate_gives_zero():
    # std = 0 and stocks return exactly the DUO rate -> every path should end at net 0
    rate = 0.027
    duo_debt, _ = simulate_loan(0, 1200, 5, rate, 5)
    returns = make_random_returns(mean=rate, std=0, n_paths=100, n_years=10)

    netto = simulate_paths(returns, 1200, 5) - duo_debt

    assert np.allclose(netto, 0, atol=1e-6)


def test_shape():
    returns = make_random_returns(mean=0.1, std=0.2, n_paths=7, n_years=10)
    assert returns.shape == (7, 10)
