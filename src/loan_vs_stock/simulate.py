import pandas as pd


def grow_one_month(balance: float, deposit: float, annual_rate: float) -> float:
    """Add the deposit at the start of the month, then grow for one month.

    annual_rate is a fraction: 0.027 means 2.7% per year.
    """
    monthly_growth = (1 + annual_rate) ** (1 / 12)
    return (balance + deposit) * monthly_growth


def simulate_loan(
    start_debt: float,
    monthly_loan: float,
    years_borrowing: int,
    annual_rate: float,
    years_waiting: int,
) -> tuple[float, pd.Series]:
    """DUO debt: borrow monthly_loan each month while studying, then let interest run.

    Returns (final debt, debt per month).
    """
    debt = start_debt
    debts = [debt]

    for _ in range(years_borrowing):
        for _ in range(12):
            debt = grow_one_month(debt, monthly_loan, annual_rate)
            debts.append(debt)

    for _ in range(years_waiting):
        for _ in range(12):
            debt = grow_one_month(debt, 0, annual_rate)
            debts.append(debt)

    return debt, pd.Series(debts)


def simulate_portfolio(
    start_value: float,
    monthly_deposit: float,
    years_depositing: int,
    returns: pd.DataFrame,
    start_year: int,
    years_holding: int,
) -> tuple[float, pd.Series]:
    """Portfolio: deposit each month, then hold. Uses the real return of each calendar year.

    returns must have Year as index and a column "SP500" with annual returns as fractions.
    Returns (final value, value per month).
    """
    value = start_value
    values = [value]

    for i in range(years_depositing):
        annual_return = returns.loc[start_year + i, "SP500"]
        for _ in range(12):
            value = grow_one_month(value, monthly_deposit, annual_return)
            values.append(value)

    for i in range(years_holding):
        annual_return = returns.loc[start_year + years_depositing + i, "SP500"]
        for _ in range(12):
            value = grow_one_month(value, 0, annual_return)
            values.append(value)

    return value, pd.Series(values)


def simulate_many_years(
    start_debt,
    start_value: float,
    monthly_deposit: float,
    years_depositing: int,
    returns: pd.DataFrame,
    annual_rate: float,
    years_holding: int,
) -> pd.DataFrame:
    year_max = returns.index.max() - years_holding - years_depositing + 1
    year_min = returns.index.min()
    rows = []

    duo_debt, _ = simulate_loan(start_debt, monthly_deposit, years_depositing, annual_rate,years_holding)
    for year in range(year_min, year_max+1):
        gross_result, _ = simulate_portfolio(start_value,
            monthly_deposit,
            years_depositing,
            returns,
            year,
            years_holding)
        rows.append({'Year': year, 'gross_result': gross_result, 'net_result': gross_result - duo_debt})
    return pd.DataFrame(rows).set_index('Year')

def summarize_positive_years(df):
    positive = df['net_result']  >= 0
   
    return {
        "n_positive": positive.sum(),
        "n_negative": len(positive) - positive.sum(),
        "best_year": df["net_result"].idxmax(),
        "worst_year": df["net_result"].idxmin(),
        "median_net": df["net_result"].median(),
    }

