"""Run the full model for one config: data in, simulated paths out.

Loading the data files is separate from running, so many scenarios (e.g. different hours per
week) can reuse the same data without reading the files again.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from loan_vs_stock.config import ModelConfig
from loan_vs_stock.history import build_history, load_jst
from loan_vs_stock.income import (
    load_cbs_wages,
    load_couple_shares,
    make_exemption_path,
    make_income_paths,
    make_partner_debtor_flags,
    make_partner_flags,
    make_wage_profile,
    own_income_share,
)
from loan_vs_stock.lifecycle import LifecycleResult, simulate_lifecycle
from loan_vs_stock.markets import MarketPaths, simulate_markets


@dataclass
class InputData:
    """All raw inputs the model reads from data/raw/."""

    history: pd.DataFrame  # JST: rate, inflation, asset returns in EUR per year
    wages: pd.DataFrame  # CBS 83815NED hourly wages
    couple_shares: pd.Series  # CBS 86411NED share living as a couple per age


@dataclass
class ScenarioRun:
    cfg: ModelConfig
    markets: MarketPaths
    income: np.ndarray  # (n_paths, n_years) household income counted by DUO, nominal
    exemption: np.ndarray  # (n_paths, n_years) DUO exemption, nominal
    result: LifecycleResult


def load_inputs(cfg: ModelConfig) -> InputData:
    history = build_history(load_jst(), cfg.history_start, cfg.history_end)
    return InputData(history, load_cbs_wages(), load_couple_shares())


def run_scenario(cfg: ModelConfig, data: InputData) -> ScenarioRun:
    """Markets, income, partner and the SF35 loan life for every path; every strategy."""
    markets = simulate_markets(data.history, cfg)
    wages = (
        make_wage_profile(cfg, data.wages)
        if cfg.income_model == "cbs_profile"
        else None
    )
    partner = make_partner_flags(cfg, data.couple_shares)
    income = make_income_paths(cfg, wages, partner)
    exemption = make_exemption_path(cfg, partner)

    # every strategy gets its own account; "don't borrow" is the zero line
    accounts = {"save": markets.savings_rate, **markets.asset_returns}
    result = simulate_lifecycle(
        cfg,
        markets.duo_rate,
        accounts,
        markets.savings_rate,
        income,
        exemption,
        own_income_share=own_income_share(cfg, partner),
        partner_is_debtor=make_partner_debtor_flags(cfg, partner),
    )
    return ScenarioRun(cfg, markets, income, exemption, result)
