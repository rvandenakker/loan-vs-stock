"""Income paths and the DUO exemption per year.

Two income models (cfg.income_model):

"cbs_profile" (default, Reinier's choice D7): the career path of a real hbo-bachelor graduate.
    CBS table 83815NED gives the median hourly wage 0, 1, 2, 3, 4, 5 and 10 years after leaving
    higher education. We use the values that were all measured in the SAME calendar year (the
    diagonal of the table). Comparing them shows how much more someone earns with more years of
    experience, without mixing in general wage inflation. Example (all field of study, 2024 wages):
        years after leaving   0      1      2      3      4      5      10
        hourly wage (EUR)   20.43  22.20  23.85  25.16  26.36  27.63  32.32
    Hourly wage -> yearly income: x hours per week x 52 x (1 + holiday pay). Then every year is
    moved to its own calendar year with general wage growth.

"simple": start_income growing at income_growth per year (the first placeholder).

Both models add the same luck: permanent shocks (a promotion or a bad job stays with you), drawn
as normal(0, std) in logs. The correction -0.5 * std^2 per year keeps the AVERAGE income on the
trend; without it, lognormal noise would push the mean income up.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from loan_vs_stock.config import ModelConfig

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CBS_WAGE_FILE = PROJECT_ROOT / "data" / "raw" / "cbs_83815NED_hbo_bachelor.csv"
CBS_COUPLES_FILE = PROJECT_ROOT / "data" / "raw" / "cbs_86411NED_couples_2025.csv"
WEEKS_PER_YEAR = 52


@dataclass
class WageProfile:
    """Hourly wage per year of experience (index 0 = first year after leaving), one wage level."""

    hourly: np.ndarray
    measure_year: int  # calendar year whose wage level these numbers are in


def load_cbs_wages(path: Path = CBS_WAGE_FILE) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"{path} is missing. Run `uv run python scripts/download_cbs_wages.py`."
        )
    return pd.read_csv(path)


def years_after_leaving(label: str) -> int:
    """'Direct na verlaten onderwijs' -> 0, '5 jaar na verlaten onderwijs' -> 5."""
    return 0 if label.startswith("Direct") else int(label.split()[0])


def cbs_profile_points(table: pd.DataFrame, study_field: str) -> tuple[pd.Series, int]:
    """Latest hourly wage per 'years after leaving', checked to be measured in one calendar year.

    A cohort labelled 2013/'14 left school in 2014; 10 years after leaving is then 2024.
    Returns (wage per years-after-leaving, that calendar year).
    """
    rows = table[table["Studierichting_label"] == study_field].dropna(
        subset=["UurloonWerknemersNaVerlatenHo_1"]
    )
    if rows.empty:
        raise ValueError(f"No CBS wages for study field {study_field!r}")
    rows = rows.assign(
        years=rows["Peilmoment_label"].map(years_after_leaving),
        cohort_left=rows["Perioden_label"].str[:4].astype(int) + 1,
    )
    latest = rows.loc[rows.groupby("years")["cohort_left"].idxmax()].set_index("years")
    measured_in = latest["cohort_left"] + latest.index
    if measured_in.nunique() != 1:
        # if CBS ever publishes one point later than the others, the profile would mix wage levels
        raise ValueError(
            f"CBS points measured in different years: {measured_in.to_dict()}"
        )
    return latest["UurloonWerknemersNaVerlatenHo_1"].sort_index(), int(
        measured_in.iloc[0]
    )


def career_profile(
    points: pd.Series, n_years: int, growth_after: float, years_until_peak: int
) -> np.ndarray:
    """Hourly wage for every year of experience 0 .. n_years-1.

    - years in the CBS table: the CBS value
    - years between two CBS points (6-9): constant growth from one point to the next
    - after the last point: growth_after per year until years_until_peak, then flat
    """
    known = points.index.to_numpy()
    years = np.arange(n_years)
    # interpolate in logs = constant yearly growth between two points
    profile = np.exp(np.interp(years, known, np.log(points.to_numpy())))
    last = known.max()
    extra_years = np.clip(years - last, 0, max(years_until_peak - last, 0))
    return profile * (1 + growth_after) ** extra_years


def make_wage_profile(cfg: ModelConfig, table: pd.DataFrame) -> WageProfile:
    points, measure_year = cbs_profile_points(table, cfg.study_field)
    graduation_age = cfg.start_age + cfg.study_years
    hourly = career_profile(
        points,
        n_years=cfg.lifecycle_years,
        growth_after=cfg.career_growth_after_profile,
        years_until_peak=cfg.career_peak_age - graduation_age,
    )
    return WageProfile(hourly, measure_year)


def load_couple_shares(path: Path = CBS_COUPLES_FILE) -> pd.Series:
    """Share of people living as a couple, per year of age (CBS 86411NED, 1 January 2025).

    Example: age 25 -> 0.30, age 30 -> 0.58, age 35 -> 0.69, from 40 on about 0.71.
    """
    if not path.exists():
        raise FileNotFoundError(
            f"{path} is missing. Run `uv run python scripts/download_cbs_partners.py`."
        )
    table = pd.read_csv(path)
    counts = table.pivot(
        index="Leeftijd_label",
        columns="PositieInHuishouden_label",
        values="PersonenInHuishoudens_1",
    )
    counts = counts[counts.index.str.match(r"^\d+ jaar$")]  # single ages, no age groups
    counts.index = counts.index.str.split().str[0].astype(int)
    counts = counts.sort_index()
    return counts["Totaal samenwonende personen in paren"] / counts["Totaal"]


def make_partner_flags(
    cfg: ModelConfig, couple_shares: pd.Series | None = None
) -> np.ndarray:
    """True where a path has a fiscal partner, shape (n_paths, lifecycle_years).

    "cbs_share": every path draws one number u between 0 and 1. It has a partner from the first
    age at which the CBS couple share is above u. So a path with u = 0.4 gets a partner at about
    27, and with u = 0.8 never (the share stops at ~0.72). We use the running maximum of the
    share, so once you have a partner you keep one: breakups are not modelled.
    """
    shape = (cfg.n_paths, cfg.lifecycle_years)
    if cfg.partner_model == "none":
        return np.zeros(shape, dtype=bool)
    if cfg.partner_model == "always":
        working = np.arange(cfg.lifecycle_years) >= cfg.study_years
        return np.broadcast_to(working, shape).copy()
    if couple_shares is None:
        raise ValueError(
            "partner_model 'cbs_share' needs couple_shares (load_couple_shares)"
        )
    ages = cfg.start_age + np.arange(cfg.lifecycle_years)
    share_at_age = couple_shares.cummax().reindex(ages).ffill().to_numpy()
    u = np.random.default_rng(cfg.partner_seed).random(cfg.n_paths)
    return u[:, None] < share_at_age[None, :]


def make_partner_debtor_flags(cfg: ModelConfig, partner: np.ndarray) -> np.ndarray:
    """True where you have a partner AND that partner has a DUO debt too, (n_paths, n_years).

    Whether a path's partner has a debt is drawn once per path (partner_debt_share).
    """
    has_debt = (
        np.random.default_rng(cfg.partner_debt_seed).random(cfg.n_paths)
        < cfg.partner_debt_share
    )
    return partner & has_debt[:, None]


def own_income_share(cfg: ModelConfig, partner: np.ndarray) -> np.ndarray:
    """Your share of the household income: 1 when single, 1 / (1 + ratio) with a partner."""
    return 1 / (1 + cfg.partner_income_ratio * partner)


def make_income_paths(
    cfg: ModelConfig,
    wages: WageProfile | None = None,
    partner: np.ndarray | None = None,
) -> np.ndarray:
    """Household income counted by DUO, per path per year, shape (n_paths, lifecycle_years).

    partner: True where the path has a fiscal partner (make_partner_flags); None = single.
    """
    n_years = cfg.lifecycle_years
    rng = np.random.default_rng(cfg.income_seed)

    # True from the first year after studying
    working = np.arange(n_years) >= cfg.study_years
    # -1 while studying, 0 in the first working year, then 1, 2, ...
    years_working = np.maximum(np.cumsum(working) - 1, 0)

    shocks = rng.normal(0, cfg.income_shock_std, size=(cfg.n_paths, n_years))
    # no luck before the career starts, and the first working year is exactly on the trend,
    # so after k working years a path has had exactly k shocks
    shocks[:, ~working | (years_working == 0)] = 0
    correction = 0.5 * cfg.income_shock_std**2 * years_working
    log_luck = np.cumsum(shocks, axis=1) - correction

    trend = income_trend(cfg, years_working, wages)
    own_income = np.where(working, trend * np.exp(log_luck), 0.0)

    # DUO counts the joint income with a fiscal partner (duo.nl uw-inkomen).
    # Simple: the partner earns partner_income_ratio times your income, with your luck.
    if partner is None:
        return own_income
    return own_income * (1 + cfg.partner_income_ratio * partner)


def income_trend(
    cfg: ModelConfig, years_working: np.ndarray, wages: WageProfile | None
) -> np.ndarray:
    """Yearly income without luck, per simulation year (only used where you are working)."""
    if cfg.income_model == "simple":
        return cfg.start_income * (1 + cfg.income_growth) ** years_working
    if wages is None:
        raise ValueError(
            "income_model 'cbs_profile' needs a WageProfile (make_wage_profile)"
        )
    yearly_at_measure_year = (
        wages.hourly[years_working]
        * cfg.hours_per_week
        * WEEKS_PER_YEAR
        * (1 + cfg.holiday_pay)
    )
    calendar_years = cfg.first_study_year + np.arange(cfg.lifecycle_years)
    return yearly_at_measure_year * (1 + cfg.wage_growth) ** (
        calendar_years - wages.measure_year
    )


def make_exemption_path(
    cfg: ModelConfig, partner: np.ndarray | None = None
) -> np.ndarray:
    """DUO exemption (draagkrachtvrije voet) per path per year, shape (n_paths, lifecycle_years).

    Single: 100% of the minimum wage; with a partner: 143% (duo.nl berekening-maandbedrag).
    The exemption is tied to the minimum wage, which grows with wages, so it is grown from the
    published amount at exemption_growth per year.
    """
    if partner is None:
        partner = np.zeros((cfg.n_paths, cfg.lifecycle_years), dtype=bool)
    base = np.where(partner, cfg.exemption_partner, cfg.exemption_single)
    calendar_years = cfg.first_study_year + np.arange(cfg.lifecycle_years)
    return base * (1 + cfg.exemption_growth) ** (
        calendar_years - cfg.exemption_base_year
    )
