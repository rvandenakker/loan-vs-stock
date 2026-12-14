from dataclasses import replace

import pytest

from loan_vs_stock.config import DEFAULT_CONFIG, ModelConfig
from loan_vs_stock.simulate import simulate_loan


def test_old_check_value_through_config():
    # The Level 1-4 setup (1,200/month, 5 years borrowing, 5 years waiting) must still give 88,087
    cfg = replace(
        DEFAULT_CONFIG,
        loan_monthly=1200,
        tuition_credit_monthly=0,
        study_years=5,
        borrowing_years=5,
        years_after_borrowing=5,
    )
    debt, _ = simulate_loan(
        cfg.start_debt,
        cfg.interest_bearing_monthly,
        cfg.borrowing_years,
        cfg.duo_start_rate,
        cfg.years_after_borrowing,
    )
    assert debt == pytest.approx(88_087, abs=1)


def test_borrowing_can_be_shorter_than_studying():
    # Borrowing only the first 2 of 4 study years is allowed; the horizon follows borrowing
    cfg = ModelConfig(study_years=4, borrowing_years=2, years_after_borrowing=10)
    assert cfg.study_years == 4
    assert cfg.total_years == 12


def test_borrowing_after_studying_is_refused():
    # DUO only lends while you are enrolled, so 6 years borrowing needs at least 6 years studying
    with pytest.raises(ValueError):
        ModelConfig(study_years=4, borrowing_years=6)


def test_loan_and_tuition_credit_add_up():
    cfg = ModelConfig(loan_monthly=300, tuition_credit_monthly=180)
    assert cfg.interest_bearing_monthly == 480


def test_same_seed_for_two_sources_is_refused():
    with pytest.raises(ValueError):
        ModelConfig(stock_seed=1, rate_seed=1)


def test_config_cannot_change_during_a_run():
    with pytest.raises(AttributeError):
        DEFAULT_CONFIG.loan_monthly = 0
