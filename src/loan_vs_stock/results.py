"""Turn simulated paths into the numbers we report. No plotting here (that's plots.py)."""

import numpy as np
import pandas as pd

from loan_vs_stock.config import ModelConfig
from loan_vs_stock.lifecycle import (
    LifecycleResult,
    effective_rate,
    value_of_remaining_payments,
    value_of_write_off,
)


def to_todays_euros(nominal: np.ndarray, cfg: ModelConfig) -> np.ndarray:
    """Deflate end-of-year euros to euros of the first study year.

    Year index k is the end of year k, so it is divided by (1 + inflation) ** (k + 1).
    Example: EUR 10,000 at the end of year 9 with 2% inflation = 10,000 / 1.02**10 = EUR 8,203.
    """
    years = np.arange(nominal.shape[-1])
    return nominal / (1 + cfg.inflation) ** (years + 1)


def summarize_strategies(result: LifecycleResult, cfg: ModelConfig) -> pd.DataFrame:
    """Per strategy: net worth versus not borrowing, in today's euros, at report_age and at the end.

    'don't borrow' is the zero line every other strategy is compared to, so it isn't a row.
    """
    # end of the year in which you turn report_age
    report_year = cfg.report_age - cfg.start_age - 1
    rows = []
    for name, nominal in result.net_worth.items():
        real = to_todays_euros(nominal, cfg)
        for label, values in [
            (f"age_{cfg.report_age}", real[:, report_year]),
            ("end_of_loan", real[:, -1]),
        ]:
            p5, p50, p95 = np.percentile(values, [5, 50, 95])
            rows.append(
                {
                    "strategy": name,
                    "moment": label,
                    "chance_worse_off": (values < 0).mean(),
                    "p5_real_eur": p5,
                    "median_real_eur": p50,
                    "p95_real_eur": p95,
                }
            )
    return pd.DataFrame(rows).set_index(["strategy", "moment"])


def summarize_loan(result: LifecycleResult) -> dict:
    """What the loan itself cost: effective rate (IRR) and how often part of it was written off."""
    irr = effective_rate(result.borrowed, result.payments)
    p5, p50, p95 = np.percentile(irr, [5, 50, 95])
    return {
        "effective_rate_p5": p5,
        "effective_rate_median": p50,
        "effective_rate_p95": p95,
        "chance_write_off": (result.written_off > 0.01).mean(),
        "median_written_off_nominal": np.median(result.written_off),
    }


def report_year(cfg: ModelConfig) -> int:
    """Simulation year at whose end you are report_age (year 0 = first study year at start_age)."""
    return cfg.report_age - cfg.start_age - 1


def debt_split_at_age(
    result: LifecycleResult, duo_rate: np.ndarray, cfg: ModelConfig
) -> dict[str, np.ndarray]:
    """The DUO debt at report_age in three parts, in today's euros, per path.

    on_paper           what DUO's statement says you owe
    still_to_pay       today's value of the payments you will really make from now on
    written_off_later  today's value of what will be written off at the end of the aflosfase
    on_paper = still_to_pay + written_off_later, exactly (see value_of_write_off).
    """
    year = report_year(cfg)
    deflator = (1 + cfg.inflation) ** (year + 1)
    return {
        "on_paper": result.debt_by_year[:, year] / deflator,
        "still_to_pay": value_of_remaining_payments(result.payments, duo_rate, year)
        / deflator,
        "written_off_later": value_of_write_off(result.written_off, duo_rate, year)
        / deflator,
    }


def net_worth_at_age(
    result: LifecycleResult, duo_rate: np.ndarray, cfg: ModelConfig
) -> dict[str, np.ndarray]:
    """Head start at report_age (DECISIONS.md D6), today's euros, per strategy and path.

    Net worth = account - what you will still really pay DUO (- money paid from your own pocket).
    Debt that will be written off is not counted as debt: you will never pay it.
    """
    year = report_year(cfg)
    deflator = (1 + cfg.inflation) ** (year + 1)
    written_off_later = debt_split_at_age(result, duo_rate, cfg)["written_off_later"]
    return {
        name: nominal[:, year] / deflator + written_off_later
        for name, nominal in result.net_worth.items()
    }


def summarize_debt_at_age(
    result: LifecycleResult, duo_rate: np.ndarray, cfg: ModelConfig
) -> pd.DataFrame:
    """Mean and percentiles of the three debt parts. Means add up; medians don't have to."""
    rows = {}
    for part, values in debt_split_at_age(result, duo_rate, cfg).items():
        p5, p50, p95 = np.percentile(values, [5, 50, 95])
        rows[part] = {"mean": values.mean(), "p5": p5, "median": p50, "p95": p95}
    return pd.DataFrame(rows).T


def summarize_at_age(
    result: LifecycleResult, duo_rate: np.ndarray, cfg: ModelConfig
) -> pd.DataFrame:
    """Per strategy: net worth at report_age versus not borrowing (which is 0)."""
    split = debt_split_at_age(result, duo_rate, cfg)
    rows = {}
    for name, values in net_worth_at_age(result, duo_rate, cfg).items():
        p5, p50, p95 = np.percentile(values, [5, 50, 95])
        on_paper = values - split["written_off_later"]
        rows[name] = {
            "chance_worse_off": (values < 0).mean(),
            "p5": p5,
            "median": p50,
            "p95": p95,
            "median_if_all_debt_counted": np.median(on_paper),
        }
    return pd.DataFrame(rows).T


def ages(cfg: ModelConfig) -> np.ndarray:
    """Age at the end of every simulation year: 19, 20, ... (year 0 ends at start_age + 1)."""
    return cfg.start_age + 1 + np.arange(cfg.lifecycle_years)


def net_worth_by_age(
    result: LifecycleResult, duo_rate: np.ndarray, cfg: ModelConfig
) -> dict[str, np.ndarray]:
    """Net worth at the end of every year, today's euros, debt counted at value (D6/D8).

    Same definition as net_worth_at_age, for every year: debt that will be written off later
    doesn't count as debt.
    """
    n_years = result.debt_by_year.shape[1]
    write_off_value = np.column_stack(
        [
            value_of_write_off(result.written_off, duo_rate, y)
            for y in range(n_years - 1)
        ]
        + [
            np.zeros_like(result.written_off)
        ]  # in the last year the write-off has happened
    )
    return {
        name: to_todays_euros(nominal + write_off_value, cfg)
        for name, nominal in result.net_worth.items()
    }


def percentiles_by_age(
    values: np.ndarray, cfg: ModelConfig, percentiles=(5, 25, 50, 75, 95)
) -> pd.DataFrame:
    """Percentiles over paths for every year: rows = age, columns = p5, p25, ..."""
    table = np.percentile(values, percentiles, axis=0).T
    return pd.DataFrame(table, index=ages(cfg), columns=[f"p{p}" for p in percentiles])


def outcome_spread_at_age(
    result: LifecycleResult, duo_rate: np.ndarray, cfg: ModelConfig
) -> pd.DataFrame:
    """Per strategy at report_age: p5, p25, median, p75, p95 and the chance of being worse off."""
    rows = {}
    for name, values in net_worth_at_age(result, duo_rate, cfg).items():
        p = np.percentile(values, [5, 25, 50, 75, 95])
        rows[name] = dict(zip(["p5", "p25", "p50", "p75", "p95"], p)) | {
            "chance_worse_off": (values < 0).mean()
        }
    return pd.DataFrame(rows).T


def income_and_exemption_by_age(
    income: np.ndarray, exemption: np.ndarray, cfg: ModelConfig
) -> pd.DataFrame:
    """Median household income (with p5-p95) and median exemption per age, today's euros.

    Only the working years: while studying there is no income to compare.
    """
    working = np.arange(cfg.lifecycle_years) >= cfg.study_years
    real_income = to_todays_euros(income, cfg)
    real_exemption = to_todays_euros(exemption, cfg)
    table = pd.DataFrame(
        {
            "income_p5": np.percentile(real_income, 5, axis=0),
            "income_p50": np.median(real_income, axis=0),
            "income_p95": np.percentile(real_income, 95, axis=0),
            "exemption": np.median(real_exemption, axis=0),
        },
        index=ages(cfg),
    )
    return table[working]
