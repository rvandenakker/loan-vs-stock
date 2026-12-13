import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from loan_vs_stock.backtest import simulate_many_years, summarize_positive_years
from loan_vs_stock.data import load_returns
from loan_vs_stock.montecarlo import (
    make_bootstrap_returns,
    make_random_returns,
    make_rate_paths,
    simulate_paths,
    summarize_paths,
)
from loan_vs_stock.plots import plot_montecarlo, plot_startyear_returns
from loan_vs_stock.simulate import simulate_loan, simulate_portfolio

START_DEBT = 0
START_PORTFOLIO = 0
MONTHLY_LOAN = 1200  # euros borrowed and invested per month
DUO_RATE = 0.027  # DUO interest fraction
YEARS_STUDYING = 5  # years you borrow and invest
YEARS_AFTER = 10  # years you stay exposed without investing your DUO
START_YEAR = 2015  # first year of stock returns 
N_PATHS = 10_000  # number of simulated futures 
DUO_STD = 0.008 #found by looking at the historical duo interest rates: 0.008



def run_single_start(returns: pd.DataFrame) -> None:
    """Level 2: one start year."""
    final_debt, _ = simulate_loan(
        START_DEBT, MONTHLY_LOAN, YEARS_STUDYING, DUO_RATE, YEARS_AFTER
    )
    final_value, _ = simulate_portfolio(
        START_PORTFOLIO, MONTHLY_LOAN, YEARS_STUDYING, returns, START_YEAR, YEARS_AFTER
    )

    print(f"Debt:      €{final_debt:,.0f}")
    print(f"Portfolio: €{final_value:,.0f}")
    print(f"Net:       €{final_value - final_debt:,.0f}")


def run_backtest(returns: pd.DataFrame) -> None:
    """Level 3: every historical start year."""
    results = simulate_many_years(
        START_DEBT,
        START_PORTFOLIO,
        MONTHLY_LOAN,
        YEARS_STUDYING,
        returns,
        DUO_RATE,
        YEARS_AFTER,
    )
    print(summarize_positive_years(results))

    plot_startyear_returns(results, YEARS_STUDYING, YEARS_AFTER, DUO_RATE)
    plt.show()

def run_montecarlo(returns: pd.DataFrame) -> None:
    """Level 4: random futures, normal vs bootstrap."""
    mean = returns["SP500"].mean()
    std = returns["SP500"].std()
    n_years = YEARS_STUDYING + YEARS_AFTER

    rate_paths = make_rate_paths(DUO_RATE, DUO_STD, N_PATHS, YEARS_STUDYING, YEARS_AFTER)
    duo_debt = simulate_paths(rate_paths, MONTHLY_LOAN, YEARS_STUDYING)

    stock_returns = {
        "Normal": make_random_returns(mean, std, N_PATHS, n_years),
        "Bootstrap": make_bootstrap_returns(returns["SP500"], N_PATHS, n_years),
    }

    nettos = {}
    summaries = {}
    for name, matrix in stock_returns.items():
        nettos[name] = simulate_paths(matrix, MONTHLY_LOAN, YEARS_STUDYING) - duo_debt
        summaries[name] = summarize_paths(nettos[name])

    plot_montecarlo(nettos, summaries, YEARS_STUDYING, YEARS_AFTER)
    plt.show()
    


def main() -> None:
    returns = load_returns()
    print(returns["SP500"].skew(), returns["SP500"].kurt())
    # pick what to run
    # run_single_start(returns)
    # run_backtest(returns)
    run_montecarlo(returns)