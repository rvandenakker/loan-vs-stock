import numpy as np
import pandas as pd
import pytest

from loan_vs_stock.config import ModelConfig
from loan_vs_stock.income import (
    WageProfile,
    career_profile,
    cbs_profile_points,
    make_income_paths,
    years_after_leaving,
)


def cbs_rows(rows: list[tuple[str, str, float]]) -> pd.DataFrame:
    """Small fake CBS table: (cohort label, peilmoment label, hourly wage)."""
    return pd.DataFrame(
        {
            "Studierichting_label": "Totaal",
            "Perioden_label": [r[0] for r in rows],
            "Peilmoment_label": [r[1] for r in rows],
            "UurloonWerknemersNaVerlatenHo_1": [r[2] for r in rows],
        }
    )


def test_years_after_leaving_labels():
    assert years_after_leaving("Direct na verlaten onderwijs") == 0
    assert years_after_leaving("10 jaar na verlaten onderwijs") == 10


def test_profile_uses_the_diagonal_measured_in_one_year():
    table = cbs_rows(
        [
            ("2022/'23", "Direct na verlaten onderwijs", 19.0),  # measured 2023: older
            ("2023/'24", "Direct na verlaten onderwijs", 20.0),  # measured 2024
            ("2022/'23", "1 jaar na verlaten onderwijs", 22.0),  # measured 2024
        ]
    )
    points, year = cbs_profile_points(table, "Totaal")
    assert year == 2024
    assert points.to_dict() == {0: 20.0, 1: 22.0}


def test_profile_measured_in_different_years_is_refused():
    table = cbs_rows(
        [
            ("2023/'24", "Direct na verlaten onderwijs", 20.0),  # measured 2024
            ("2021/'22", "1 jaar na verlaten onderwijs", 22.0),  # measured 2023
        ]
    )
    with pytest.raises(ValueError):
        cbs_profile_points(table, "Totaal")


def test_career_profile_interpolates_and_extends():
    points = pd.Series({0: 20.0, 5: 30.0, 10: 40.0})
    profile = career_profile(points, n_years=14, growth_after=0.01, years_until_peak=12)
    assert profile[5] == pytest.approx(30.0)
    # between 5 and 10: constant growth, so year 7 is 30 * (40/30) ** (2/5)
    assert profile[7] == pytest.approx(30 * (40 / 30) ** 0.4)
    assert profile[11] == pytest.approx(40 * 1.01)
    assert profile[13] == pytest.approx(40 * 1.01**2)  # peak at 12 years: flat after


def test_cbs_income_hand_value():
    # 20 EUR/hour, 36 hours, 52 weeks, 8% holiday pay = 40,435.20 at the wage level of 2031
    cfg = ModelConfig(n_paths=1, income_shock_std=0, wage_growth=0.0)
    wages = WageProfile(hourly=np.full(cfg.lifecycle_years, 20.0), measure_year=2031)
    income = make_income_paths(cfg, wages)
    assert income[0, cfg.study_years] == pytest.approx(20 * 36 * 52 * 1.08)


def test_cbs_income_moves_with_wage_growth():
    # measured in 2024, first working year 2031: 7 years of 3% wage growth on top
    cfg = ModelConfig(n_paths=1, income_shock_std=0, wage_growth=0.03)
    wages = WageProfile(hourly=np.full(cfg.lifecycle_years, 20.0), measure_year=2024)
    income = make_income_paths(cfg, wages)
    assert income[0, cfg.study_years] == pytest.approx(20 * 36 * 52 * 1.08 * 1.03**7)


def test_partner_flags_follow_the_cbs_share():
    # share 0 until 24, 0.5 from 25, 0.8 from 30: about half the paths have a partner at 27
    from loan_vs_stock.income import make_partner_flags

    shares = pd.Series({18: 0.0, 24: 0.0, 25: 0.5, 30: 0.8, 70: 0.8})
    cfg = ModelConfig(n_paths=20_000, partner_model="cbs_share")
    flags = make_partner_flags(cfg, shares.reindex(range(18, 71)).ffill())
    at_22, at_27, at_35 = (age - cfg.start_age for age in (22, 27, 35))
    assert flags[:, at_22].mean() == 0
    assert flags[:, at_27].mean() == pytest.approx(0.5, abs=0.02)
    assert flags[:, at_35].mean() == pytest.approx(0.8, abs=0.02)
    # once a partner, always a partner
    assert np.all(np.diff(flags.astype(int), axis=1) >= 0)


def test_partner_doubles_income_and_raises_exemption():
    from loan_vs_stock.income import make_exemption_path

    cfg = ModelConfig(n_paths=1, income_shock_std=0, partner_income_ratio=1.0)
    wages = WageProfile(hourly=np.full(cfg.lifecycle_years, 20.0), measure_year=2031)
    partner = np.ones((1, cfg.lifecycle_years), dtype=bool)
    single = make_income_paths(cfg, wages)
    joint = make_income_paths(cfg, wages, partner)
    assert joint[0, cfg.study_years] == pytest.approx(2 * single[0, cfg.study_years])
    exemption = make_exemption_path(cfg, partner)
    assert exemption[0, 0] == pytest.approx(cfg.exemption_partner)  # 2027 = base year
