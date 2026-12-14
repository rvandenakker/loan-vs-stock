"""Simulated futures for interest rates and asset returns, built from history (DECISIONS.md D1).

Why not draw stock returns on their own? The DUO rate follows the Dutch bond yield. A year like
1980 had +19% stocks, but also a 10% yield. Pairing that +19% with today's 2.7% DUO rate would
hand the strategy a premium that never existed. So we take from each historical year:
  - the excess return of every asset over the Dutch rate (what stocks earned ON TOP of bonds), and
  - the change in the Dutch rate that year,
always together, from the same year. The simulated rate starts at today's level and moves with
the historical changes; each asset returns "simulated rate + historical excess".

Years are drawn in blocks of consecutive years (block bootstrap), so streaks like the 1970s or
2000-2002 survive instead of being shuffled away.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from loan_vs_stock.config import ModelConfig
from loan_vs_stock.history import excess_returns


@dataclass
class MarketPaths:
    """Every array is shaped (n_paths, n_years); year 0 is the first study year."""

    market_rate: np.ndarray  # simulated Dutch 5-year yield, can go below 0
    # what DUO charges: floored at 0, yearly while studying, then locked
    duo_rate: np.ndarray
    # savings account rate: market rate minus a spread, floored at 0
    savings_rate: np.ndarray
    asset_returns: dict[str, np.ndarray]  # nominal EUR return per asset


def block_bootstrap_indices(
    n_rows: int, n_paths: int, n_years: int, block_years: int, seed: int
) -> np.ndarray:
    """Row numbers to take from history, drawn in blocks of consecutive years.

    Each block starts at a random row and runs block_years rows on. At the end of history it
    wraps around to the start (circular), so every year has the same chance to be drawn.

    Example, n_rows=10, block_years=3, one path of 7 years, block starts drawn as [8, 2, 5]:
        [8 9 0 | 2 3 4 | 5]
    """
    rng = np.random.default_rng(seed)
    n_blocks = -(-n_years // block_years)  # ceiling division
    starts = rng.integers(0, n_rows, size=(n_paths, n_blocks))
    offsets = np.arange(block_years)
    # (paths, blocks, 1) + (block_years,) -> (paths, blocks, block_years), then flatten the blocks
    rows = (starts[:, :, None] + offsets) % n_rows
    return rows.reshape(n_paths, -1)[:, :n_years]


def lock_after_study(
    rates: np.ndarray, study_years: int, lock_years: int
) -> np.ndarray:
    """DUO rate per year: changes every year while studying, then fixed in blocks.

    From the start of the aanloopfase (the January after your last month of studiefinanciering)
    the rate is fixed for lock_years, then reset to the market rate of that moment (duo.nl,
    terugbetalingsregels). Same index trick as make_rate_paths:
        years      [0 1 2 3 4 5 6 7 8 9 10]   study_years=4, lock_years=5
        rate_year  [0 1 2 3 4 4 4 4 4 9 9 ]
    """
    years = np.arange(rates.shape[1])
    lock_start = study_years + ((years - study_years) // lock_years) * lock_years
    rate_year = np.where(years < study_years, years, lock_start)
    return rates[:, rate_year]


def simulate_rate_path(
    rate_changes: np.ndarray, start_rate: float, reversion: float, long_run_rate: float
) -> np.ndarray:
    """Build rate levels from yearly changes.

    reversion = 0 is a pure random walk (the rate can drift anywhere).
    reversion = 0.1 pulls 10% of the gap to long_run_rate back each year, so rates don't wander off.
    Year 0 is start_rate; every next year adds one drawn change.
    """
    n_paths, n_years = rate_changes.shape
    rates = np.empty((n_paths, n_years))
    rates[:, 0] = start_rate
    for year in range(1, n_years):
        previous = rates[:, year - 1]
        pull = reversion * (long_run_rate - previous)
        rates[:, year] = previous + pull + rate_changes[:, year]
    return rates


def simulate_markets(history: pd.DataFrame, cfg: ModelConfig) -> MarketPaths:
    """Draw cfg.n_paths futures of rates and returns from the historical (rate, return) pairs."""
    # the change of the rate needs the year before, so the first year of history drops out
    rate_change = history["nl_rate"].diff()
    excess = excess_returns(history)
    usable = rate_change.notna()
    rate_change, excess = rate_change[usable].to_numpy(), excess[usable]
    if cfg.demean_rate_changes:
        # Dutch rates fell from 3.3% (1950) to -0.4% (2020). Drawing those changes as they are
        # would build that one-off fall into every future (about -2pp over 40 years). Removing
        # the average change keeps how much rates move, but not the direction of this sample.
        rate_change = rate_change - rate_change.mean()

    rows = block_bootstrap_indices(
        len(excess), cfg.n_paths, cfg.lifecycle_years, cfg.block_years, cfg.market_seed
    )
    market_rate = simulate_rate_path(
        rate_change[rows], cfg.duo_start_rate, cfg.rate_reversion, cfg.long_run_rate
    )

    duo_rate = lock_after_study(
        np.maximum(market_rate, 0), cfg.study_years, cfg.rate_lock_years
    )
    savings_rate = np.maximum(market_rate - cfg.savings_spread, 0)
    asset_returns = {
        name: market_rate + excess[name].to_numpy()[rows] for name in excess.columns
    }
    return MarketPaths(market_rate, duo_rate, savings_rate, asset_returns)
