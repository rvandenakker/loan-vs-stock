"""Make the Level 5 figures: `uv run loan-vs-stock-plots`.

Computes everything with the default config (config.py), saves each figure as PNG in figures/
and opens them. Add --no-show to only save (handy for the README or on a server).
"""

import sys
from dataclasses import replace
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from loan_vs_stock.config import DEFAULT_CONFIG, ModelConfig
from loan_vs_stock.plots import (
    plot_debt_split_by_hours,
    plot_head_start_fan,
    plot_income_vs_exemption,
    plot_outcomes_at_age,
)
from loan_vs_stock.results import (
    debt_split_at_age,
    income_and_exemption_by_age,
    net_worth_by_age,
    outcome_spread_at_age,
    percentiles_by_age,
)
from loan_vs_stock.scenarios import load_inputs, run_scenario

FIGURES_DIR = Path(__file__).resolve().parents[2] / "figures"
HOURS_SCENARIOS = [16, 24, 32, 36]  # hours per week for the debt-split figure

# readable names for the strategies in the figures
LABELS = {
    "save": "lenen + sparen",
    "world_dev_eq_eur": "lenen + wereldindex",
    "europe_eq_eur": "lenen + Europa",
    "us_eq_eur": "lenen + VS",
    "nl_eq_eur": "lenen + Nederland",
}


def debt_split_by_hours(cfg: ModelConfig, data) -> pd.DataFrame:
    """Mean debt parts at report_age for every hours-per-week scenario."""
    rows = {}
    for hours in HOURS_SCENARIOS:
        run = run_scenario(replace(cfg, hours_per_week=hours), data)
        split = debt_split_at_age(run.result, run.markets.duo_rate, run.cfg)
        rows[hours] = {part: values.mean() for part, values in split.items()}
    return pd.DataFrame(rows).T


def main(cfg: ModelConfig = DEFAULT_CONFIG) -> None:
    show = "--no-show" not in sys.argv
    print("Loading data and simulating ...")
    data = load_inputs(cfg)
    run = run_scenario(cfg, data)
    duo_rate = run.markets.duo_rate

    net_worth = net_worth_by_age(run.result, duo_rate, cfg)
    figures = {
        "1_income_vs_exemption": plot_income_vs_exemption(
            income_and_exemption_by_age(run.income, run.exemption, cfg), cfg.report_age
        ),
        "2_debt_split_by_hours": plot_debt_split_by_hours(
            debt_split_by_hours(cfg, data), cfg.report_age
        ),
        "3_head_start_over_age": plot_head_start_fan(
            {
                name: percentiles_by_age(net_worth[name], cfg)
                for name in ["world_dev_eq_eur", "save"]
            },
            LABELS,
            cfg.report_age,
        ),
        "4_outcomes_at_age": plot_outcomes_at_age(
            outcome_spread_at_age(run.result, duo_rate, cfg), LABELS, cfg.report_age
        ),
    }

    FIGURES_DIR.mkdir(exist_ok=True)
    for name, fig in figures.items():
        path = FIGURES_DIR / f"{name}.png"
        fig.savefig(path, dpi=150)
        print(f"Saved {path}")
    if show:
        plt.show()


if __name__ == "__main__":
    main()
