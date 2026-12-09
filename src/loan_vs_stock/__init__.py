import matplotlib.pyplot as plt

from loan_vs_stock.data import load_returns
from loan_vs_stock.plots import plot_startyear_returns
from loan_vs_stock.simulate import (
    simulate_loan,
    simulate_many_years,
    simulate_portfolio,
    summarize_positive_years,
)

START_DEBT = 0
START_PORTFOLIO = 0
MONTHLY_LOAN = 1200   # euros borrowed and invested per month
DUO_RATE = 0.027      # DUO interest fraction
YEARS_STUDYING = 5    # years you borrow and invest
YEARS_AFTER = 5       # years you only let it run
START_YEAR = 2015     # first year of stock returns


def main() -> None:
    returns = load_returns()

    # final_debt, _ = simulate_loan(START_DEBT, MONTHLY_LOAN, YEARS_STUDYING, DUO_RATE, YEARS_AFTER)
    # final_value, _ = simulate_portfolio(
    #     START_PORTFOLIO, MONTHLY_LOAN, YEARS_STUDYING, returns, START_YEAR, YEARS_AFTER
    # )

    # print(f"Debt:      €{final_debt:,.0f}")
    # print(f"Portfolio: €{final_value:,.0f}")
    # print(f"Net:       €{final_value - final_debt:,.0f}")

    many_years_reults = simulate_many_years(START_DEBT, START_PORTFOLIO, MONTHLY_LOAN, YEARS_STUDYING, returns, DUO_RATE, YEARS_AFTER)
    print(summarize_positive_years(many_years_reults))

    plot_startyear_returns(many_years_reults, YEARS_STUDYING, YEARS_AFTER, DUO_RATE)
    plt.show()