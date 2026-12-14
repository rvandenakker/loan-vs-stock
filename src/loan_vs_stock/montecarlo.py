import numpy as np

from loan_vs_stock.simulate import grow_one_month


def make_random_returns(
    mean: float,
    std: float,
    n_paths: int,
    n_years: int,
    seed: int = 42,
) -> np.ndarray:
    """Draw annual returns from a normal distribution.

    Shape is (n_paths, n_years): each row is one possible future.
    """
    rng = np.random.default_rng(seed)  # fixed seed -> same numbers every run
    return rng.normal(loc=mean, scale=std, size=(n_paths, n_years))


def make_bootstrap_returns(returns, n_paths, n_years, seed: int = 42):
    rng = np.random.default_rng(seed)
    return rng.choice(returns.to_numpy(), size=(n_paths, n_years), replace=True)


def simulate_paths(
    returns: np.ndarray,
    monthly_deposit: float,
    years_depositing: int,
) -> np.ndarray:
    """Grow a portfolio for every path at once.

    Returns the final portfolio value per path.
    """
    n_paths, n_years = returns.shape
    balance = np.zeros(n_paths)  # one balance per path

    for year in range(n_years):
        annual_return = returns[:, year]  # this year's return, for every path
        deposit = monthly_deposit if year < years_depositing else 0

        for _ in range(12):
            balance = grow_one_month(balance, deposit, annual_return)

    return balance


def summarize_paths(netto: np.ndarray) -> dict:
    p5, p50, p95 = np.percentile(netto, [5, 50, 95])

    return {
        "chance_negative": (netto < 0).mean(),
        "p5": p5,
        "median": p50,
        "p95": p95,
    }


def make_rate_paths(
    start_rate, std, n_paths, years_studying, years_after, lock_years=5, seed=7
):
    """DUO rate per path per year.

    The market rate moves every year as a random walk. While studying you pay
    the rate of that year. After studying the rate gets locked for lock_years,
    then reset to the market rate of that moment, and so on.
    Shape is (n_paths, years_studying + years_after).
    """
    n_years = years_studying + years_after
    n_shocks = n_years - 1  # the start rate is already known, so one shock less

    shocks = make_random_returns(0, std, n_paths, n_shocks, seed=seed)

    # each rate builds on the one before it
    rates = start_rate + np.cumsum(shocks, axis=1)

    # put the start rate in front, so we get one rate per year
    start_column = np.full((n_paths, 1), start_rate)
    rates = np.hstack([start_column, rates])

    rates = np.maximum(rates, 0)  # DUO rate is never below 0%

    # For each year: which year's rate do you pay? It's about indices, not the years themselves.
    # Example: 5 years studying, 5 after, lock 5 years.
    #   years                   [ 0  1  2  3  4  5  6  7  8  9]
    #   - years_studying        [-5 -4 -3 -2 -1  0  1  2  3  4]
    #   // lock_years           [-1 -1 -1 -1 -1  0  0  0  0  0]
    #   * lock_years            [-5 -5 -5 -5 -5  0  0  0  0  0]
    #   + years_studying        [ 0  0  0  0  0  5  5  5  5  5]  <- lock_start
    #   np.where: while studying use the year itself, after that use lock_start
    #   rate_year               [ 0  1  2  3  4  5  5  5  5  5]
    years = np.arange(n_years)
    years_since_studying = years - years_studying
    lock_start = years_studying + (years_since_studying // lock_years) * lock_years
    rate_year = np.where(years < years_studying, years, lock_start)

    return rates[:, rate_year]
