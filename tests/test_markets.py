import numpy as np
import pandas as pd
import pytest

from loan_vs_stock.config import ModelConfig
from loan_vs_stock.history import return_in_home_currency
from loan_vs_stock.income import make_income_paths
from loan_vs_stock.markets import (
    block_bootstrap_indices,
    lock_after_study,
    simulate_markets,
    simulate_rate_path,
)


def test_currency_conversion_hand_value():
    # US stocks +10% in USD while euros per dollar go 0.90 -> 0.99 (+10%): 1.1 * 1.1 - 1 = 21%
    r = return_in_home_currency(
        local_return=np.array([0.0, 0.10]),
        local_per_usd=np.array([1.0, 1.0]),  # the dollar itself
        home_per_usd=np.array([0.90, 0.99]),
    )
    assert np.isnan(r[0])  # first year has no previous exchange rate
    assert r[1] == pytest.approx(0.21)


def test_same_currency_leaves_return_unchanged():
    # a guilder return is a euro return: home and local currency are the same
    fx = np.array([2.0, 2.2, 1.8])
    r = return_in_home_currency(np.array([0.05, 0.07, -0.03]), fx, fx)
    assert r[1:] == pytest.approx([0.07, -0.03])


def test_block_bootstrap_draws_consecutive_years():
    rows = block_bootstrap_indices(
        n_rows=10, n_paths=50, n_years=9, block_years=3, seed=1
    )
    assert rows.shape == (50, 9)
    for block in range(3):
        part = rows[:, block * 3 : block * 3 + 3]
        # inside a block each next year is the next row (wrapping 9 -> 0)
        assert np.all((part[:, 1:] - part[:, :-1]) % 10 == 1)


def test_lock_after_study_example():
    rates = np.arange(11, dtype=float)[None, :]  # rate equals the year, easy to read
    locked = lock_after_study(rates, study_years=4, lock_years=5)
    assert locked[0].tolist() == [0, 1, 2, 3, 4, 4, 4, 4, 4, 9, 9]


def test_rate_path_without_reversion_is_a_cumulative_sum():
    # the first change is ignored: year 0 is the start rate
    changes = np.array([[0.0, 0.01, -0.02, 0.005]])
    path = simulate_rate_path(
        changes, start_rate=0.027, reversion=0, long_run_rate=0.03
    )
    assert path[0] == pytest.approx([0.027, 0.037, 0.017, 0.022])


def test_zero_excess_means_assets_earn_the_market_rate():
    history = pd.DataFrame(
        {
            "nl_rate": [0.03, 0.04, 0.02, 0.05],
            "nl_inflation": 0.02,
            "x_eur": [0.03, 0.04, 0.02, 0.05],
        },
        index=range(2000, 2004),
    )
    cfg = ModelConfig(n_paths=20)
    markets = simulate_markets(history, cfg)
    assert np.allclose(markets.asset_returns["x_eur"], markets.market_rate)
    assert np.all(markets.duo_rate >= 0)


def test_income_without_shocks_follows_the_trend():
    cfg = ModelConfig(
        n_paths=2,
        income_model="simple",
        income_shock_std=0,
        start_income=40_000,
        income_growth=0.035,
    )
    income = make_income_paths(cfg)
    assert income[0, : cfg.study_years].tolist() == [0, 0, 0, 0]  # studying
    assert income[0, cfg.study_years] == pytest.approx(40_000)
    assert income[0, cfg.study_years + 1] == pytest.approx(41_400)


def test_income_shocks_keep_the_average_on_the_trend():
    cfg = ModelConfig(n_paths=50_000, income_model="simple", income_shock_std=0.05)
    income = make_income_paths(cfg)
    year = cfg.study_years + 20
    trend = cfg.start_income * (1 + cfg.income_growth) ** 20
    assert income[:, year].mean() == pytest.approx(trend, rel=0.01)


def test_demeaned_rate_changes_remove_the_sample_trend():
    # history where the rate falls 1pp every year: without demeaning every future falls too
    history = pd.DataFrame(
        {
            "nl_rate": [0.10, 0.09, 0.08, 0.07, 0.06],
            "nl_inflation": 0.02,
            "x_eur": 0.05,
        },
        index=range(2000, 2005),
    )
    cfg = ModelConfig(n_paths=5, demean_rate_changes=True)
    markets = simulate_markets(history, cfg)
    assert np.allclose(markets.market_rate, cfg.duo_start_rate)
