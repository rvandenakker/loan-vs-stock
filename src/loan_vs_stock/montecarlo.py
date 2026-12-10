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


"""
this function assumes that the interest stays locked
for however long you hold. So the interest rate of year 6 will be 
"""
def make_rate_paths(start_rate, std, n_paths, years_studying, years_after, lock_years=5, seed=7):


    #we automatically lock each 5 years, to keep it 'simple'
    # one shock per year change: years_studying shocks gives years_studying + 1 rates

    n_shocks = years_studying + years_after - 1 #since we need to subtract 1 for the start rate of 2.7 that we already have
    shocks = make_random_returns(0, std, n_paths, n_shocks, seed=seed)

    # each rate builds on the one before it
    rates = start_rate + np.cumsum(shocks, axis=1)
    start_column = np.full((n_paths, 1), start_rate) #here I made the start_rate into a columns of n paths, so we can combine them with the random walk columns from rates
    rates = np.hstack([start_column, rates])

    rates = np.maximum(rates, 0)  # DUO rate is never below 0% it takes the maximum between (interest rate and 0)

    years = np.arange(n_shocks)
    years_since_studying = years - years_studying # you get [0-years_studying, ... , -1, 0 , 1, ..., years-years_studying]
    lock_start = years_studying + ((years_since_studying // lock_years) * lock_years) 
    """
    The algorithm: you are trying  for each year to get the interest rate from the year that you locked, and in year one to 5 you want the rate of the year itself. 
    Let the study period be 5, the lock last for  5 years and we are exposed for a total of 10 years.
    You start with [0, 1, ..., 9]. We want [0,1,2,3,4,5,5,5,5,5]
    So subtract the numver of study years (5), that gives [-5,-4,...,0,..,4]
    Then do intiger division round down: \\5 (the lock period). You get: [-1,-1,-1,-1,-1,0,0,0,0,0,]
    Then you multiply by 5 (the lock period): You get: [-5,-5,-5,-5,-5,0,0,0,0,0]
    Then you add the years that you are studying: [0, 0, 0, 0, 0, 5, 5, 5, 5, 5]
    Then np.where creates an array where the index from years get entered if its smaller than the amound of years you are studying, and else it adds the index from lock_start.
    Voila.
    So its about the indices, not the years themselves.
    """


    rate_year = np.where(years < years_studying, years, lock_start)

    return rates[:, rate_year]