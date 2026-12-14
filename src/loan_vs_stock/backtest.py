import pandas as pd

from loan_vs_stock.simulate import simulate_loan, simulate_portfolio


def simulate_many_years(
    start_debt: float,
    start_value: float,
    monthly_deposit: float,
    years_depositing: int,
    returns: pd.DataFrame,
    annual_rate: float,
    years_holding: int,
) -> pd.DataFrame:
    """Run the same loan + portfolio for every possible historical start year.

    Returns a DataFrame with Year as index and columns gross_result and net_result.
    """
    year_min = returns.index.min()
    year_max = (
        returns.index.max() - years_holding - years_depositing + 1
    )  # last start year that fits

    # fixed DUO rate, so the debt is the same for every start year
    duo_debt, _ = simulate_loan(
        start_debt, monthly_deposit, years_depositing, annual_rate, years_holding
    )

    rows = []
    for year in range(year_min, year_max + 1):
        gross_result, _ = simulate_portfolio(
            start_value, monthly_deposit, years_depositing, returns, year, years_holding
        )
        rows.append(
            {
                "Year": year,
                "gross_result": gross_result,
                "net_result": gross_result - duo_debt,
            }
        )

    return pd.DataFrame(rows).set_index("Year")


def summarize_positive_years(df: pd.DataFrame) -> dict:
    positive = df["net_result"] >= 0

    return {
        "n_positive": positive.sum(),
        "n_negative": len(positive) - positive.sum(),
        "best_year": df["net_result"].idxmax(),
        "worst_year": df["net_result"].idxmin(),
        "median_net": df["net_result"].median(),
    }
