import matplotlib.pyplot as plt
import pandas as pd

from loan_vs_stock.backtest import simulate_many_years, summarize_positive_years
from loan_vs_stock.config import DEFAULT_CONFIG, ModelConfig
from loan_vs_stock.data import load_returns
from loan_vs_stock.montecarlo import (
    make_bootstrap_returns,
    make_random_returns,
    make_rate_paths,
    simulate_paths,
    summarize_paths,
)
from loan_vs_stock.plots import plot_montecarlo, plot_startyear_returns
from loan_vs_stock.results import (
    summarize_at_age,
    summarize_debt_at_age,
    summarize_loan,
)
from loan_vs_stock.scenarios import load_inputs, run_scenario
from loan_vs_stock.simulate import simulate_loan, simulate_portfolio

# All model inputs live in config.py (ModelConfig). Change them there,
# or pass your own config: run_montecarlo(returns, replace(DEFAULT_CONFIG, loan_monthly=500)).


def run_single_start(returns: pd.DataFrame, cfg: ModelConfig = DEFAULT_CONFIG) -> None:
    """Level 2: one start year."""
    final_debt, _ = simulate_loan(
        cfg.start_debt,
        cfg.interest_bearing_monthly,
        cfg.borrowing_years,
        cfg.duo_start_rate,
        cfg.years_after_borrowing,
    )
    final_value, _ = simulate_portfolio(
        cfg.start_portfolio,
        cfg.interest_bearing_monthly,
        cfg.borrowing_years,
        returns,
        cfg.start_year,
        cfg.years_after_borrowing,
    )

    print(f"Debt:      €{final_debt:,.0f}")
    print(f"Portfolio: €{final_value:,.0f}")
    print(f"Net:       €{final_value - final_debt:,.0f}")


def run_backtest(returns: pd.DataFrame, cfg: ModelConfig = DEFAULT_CONFIG) -> None:
    """Level 3: every historical start year."""
    results = simulate_many_years(
        cfg.start_debt,
        cfg.start_portfolio,
        cfg.interest_bearing_monthly,
        cfg.borrowing_years,
        returns,
        cfg.duo_start_rate,
        cfg.years_after_borrowing,
    )
    print(summarize_positive_years(results))

    plot_startyear_returns(
        results, cfg.borrowing_years, cfg.years_after_borrowing, cfg.duo_start_rate
    )
    plt.show()


def run_montecarlo(returns: pd.DataFrame, cfg: ModelConfig = DEFAULT_CONFIG) -> None:
    """Level 4: random futures, normal vs bootstrap."""
    mean = returns["SP500"].mean()
    std = returns["SP500"].std()
    n_years = cfg.total_years
    monthly = cfg.interest_bearing_monthly

    # The rate floats yearly while studying and is locked in blocks after studying,
    # so the lock starts at study_years, not at borrowing_years.
    rate_paths = make_rate_paths(
        cfg.duo_start_rate,
        cfg.duo_rate_std,
        cfg.n_paths,
        cfg.study_years,
        n_years - cfg.study_years,
        lock_years=cfg.rate_lock_years,
        seed=cfg.rate_seed,
    )
    duo_debt = simulate_paths(rate_paths, monthly, cfg.borrowing_years)

    stock_returns = {
        "Normal": make_random_returns(
            mean, std, cfg.n_paths, n_years, seed=cfg.stock_seed
        ),
        "Bootstrap": make_bootstrap_returns(
            returns["SP500"], cfg.n_paths, n_years, seed=cfg.stock_seed
        ),
    }

    nettos = {}
    summaries = {}
    for name, matrix in stock_returns.items():
        nettos[name] = simulate_paths(matrix, monthly, cfg.borrowing_years) - duo_debt
        summaries[name] = summarize_paths(nettos[name])

    plot_montecarlo(nettos, summaries, cfg.borrowing_years, cfg.years_after_borrowing)
    plt.show()


def run_lifecycle(cfg: ModelConfig = DEFAULT_CONFIG) -> None:
    """Level 5: full SF35 life of the loan, three strategies, markets from JST history."""
    data = load_inputs(cfg)
    run = run_scenario(cfg, data)
    result, duo_rate, history = run.result, run.markets.duo_rate, data.history

    pd.set_option("display.float_format", "{:,.2f}".format)
    pd.set_option("display.width", 160)
    pd.set_option("display.max_columns", 10)
    print(f"History {history.index.min()}-{history.index.max()}, {cfg.n_paths:,} paths")
    print(f"\nDUO debt at age {cfg.report_age}, today's euros:")
    print(summarize_debt_at_age(result, duo_rate, cfg))
    print(f"\nNet worth at age {cfg.report_age} vs not borrowing, today's euros:")
    print(summarize_at_age(result, duo_rate, cfg))
    print(summarize_loan(result))


def main(level: int = 5) -> None:
    """Run one level. Levels 2-4 use the Damodaran S&P 500 returns, level 5 the JST history."""
    if level == 5:
        run_lifecycle()
        return
    returns = load_returns()
    runs = {2: run_single_start, 3: run_backtest, 4: run_montecarlo}
    runs[level](returns)
