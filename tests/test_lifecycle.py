import numpy as np
import pytest

from loan_vs_stock.config import ModelConfig
from loan_vs_stock.lifecycle import annuity_payment, effective_rate, simulate_lifecycle
from loan_vs_stock.simulate import grow_one_month

RATE = 0.027
CFG = ModelConfig(n_paths=3, loan_monthly=315.17, tuition_credit_monthly=224.50)
N_YEARS = CFG.lifecycle_years  # 4 studying + 2 aanloop + 35 aflos = 41


def flat(value: float) -> np.ndarray:
    """Same value on every path and in every year."""
    return np.full((CFG.n_paths, N_YEARS), value)


def run(income: float, account_rate: float = RATE):
    return simulate_lifecycle(
        CFG,
        duo_rate=flat(RATE),
        account_returns={"invest": flat(account_rate)},
        savings_rate=flat(RATE),
        income=flat(income),
        exemption=np.full(N_YEARS, CFG.exemption_single),
    )


def debt_at_repayment_start() -> float:
    """Hand calculation with Level 1's grow_one_month: 4 years borrowing, 2 years aanloopfase."""
    debt = 0.0
    for _ in range(CFG.borrowing_years * 12):
        debt = grow_one_month(debt, CFG.interest_bearing_monthly, RATE)
    for _ in range(CFG.aanloop_years * 12):
        debt = grow_one_month(debt, 0, RATE)
    return debt


def test_high_income_pays_statutory_amount_and_clears_debt():
    result = run(income=1_000_000)
    assert np.allclose(result.written_off, 0, atol=1e-6)
    # first payment = the hand-computed annuity over 35 * 12 months
    d = debt_at_repayment_start()
    i = (1 + RATE) ** (1 / 12) - 1
    statutory = d * i / (1 - (1 + i) ** -420)
    first_payment_month = CFG.repayment_start_year * 12
    assert result.payments[0, first_payment_month] == pytest.approx(statutory)


def test_fixed_rate_total_paid_matches_annuity():
    # with a fixed rate the recomputes at each rate reset give the same annuity again
    result = run(income=1_000_000)
    d = debt_at_repayment_start()
    i = (1 + RATE) ** (1 / 12) - 1
    statutory = d * i / (1 - (1 + i) ** -420)
    assert result.payments.sum(axis=1) == pytest.approx(np.full(3, 420 * statutory))


def test_income_below_exemption_pays_nothing_and_all_is_written_off():
    result = run(income=20_000)
    assert result.payments.sum() == 0
    expected = debt_at_repayment_start() * (1 + RATE) ** 35
    assert result.written_off == pytest.approx(np.full(3, expected))


def test_draagkracht_caps_the_payment():
    # income 48,000: 4% of (48,000 - 28,405.73) / 12 = 65.31 per month, below the statutory amount
    result = run(income=48_000)
    first_payment_month = CFG.repayment_start_year * 12
    expected = 0.04 * (48_000 - CFG.exemption_single) / 12
    assert result.payments[0, first_payment_month] == pytest.approx(expected)


def test_account_earning_duo_rate_gives_zero_every_year():
    # the account grows exactly like the debt and pays every installment: net worth stays 0
    result = run(income=1_000_000, account_rate=RATE)
    assert np.allclose(result.net_worth["invest"], 0, atol=1e-6)


def test_write_off_counts_as_gain_at_the_end():
    # nobody pays (income 0), account earns the DUO rate: at the end the debt disappears,
    # so net worth jumps to the full account value
    result = run(income=0)
    final = result.net_worth["invest"][:, -1]
    assert final == pytest.approx(result.written_off)


def test_effective_rate_full_repayment_equals_duo_rate():
    result = run(income=1_000_000)
    assert effective_rate(result.borrowed, result.payments) == pytest.approx(
        np.full(3, RATE), abs=1e-6
    )


def test_effective_rate_is_minus_100_when_nothing_is_paid():
    result = run(income=0)
    assert np.all(effective_rate(result.borrowed, result.payments) == -1)


def test_annuity_with_zero_rate_is_debt_over_months():
    assert annuity_payment(np.array([1200.0]), np.array([0.0]), 12) == pytest.approx(
        100
    )


def test_full_repayment_debt_value_equals_paper_debt():
    # whoever repays everything owes exactly the paper amount: no insurance value
    from loan_vs_stock.lifecycle import value_of_remaining_payments

    result = run(income=1_000_000)
    year = 16
    value = value_of_remaining_payments(result.payments, flat(RATE), year)
    assert value == pytest.approx(result.debt_by_year[:, year])


def test_nobody_pays_debt_value_is_zero():
    from loan_vs_stock.lifecycle import value_of_remaining_payments

    result = run(income=0)
    assert np.all(value_of_remaining_payments(result.payments, flat(RATE), 16) == 0)


def test_paper_debt_splits_into_payments_and_write_off():
    # someone who pays part (income 48,000) and gets the rest written off
    from loan_vs_stock.lifecycle import value_of_remaining_payments, value_of_write_off

    result = run(income=48_000)
    year = 16
    paid = value_of_remaining_payments(result.payments, flat(RATE), year)
    written = value_of_write_off(result.written_off, flat(RATE), year)
    assert np.all(paid > 0) and np.all(written > 0)  # both parts really occur here
    assert paid + written == pytest.approx(result.debt_by_year[:, year])


def test_net_worth_by_age_matches_the_headline_number():
    # the fan chart and the table at 35 must show the same number for the same path
    from loan_vs_stock.results import net_worth_at_age, net_worth_by_age, report_year

    result = run(income=48_000, account_rate=0.06)
    by_age = net_worth_by_age(result, flat(RATE), CFG)["invest"]
    at_age = net_worth_at_age(result, flat(RATE), CFG)["invest"]
    assert by_age[:, report_year(CFG)] == pytest.approx(at_age)


def test_art_6_14_partner_without_debt_gives_you_everything():
    from loan_vs_stock.lifecycle import my_draagkracht

    mine = my_draagkracht(
        np.array([265.0]), np.array([0.5]), np.array([False]), np.array([106.0])
    )
    assert mine == pytest.approx([265.0])


def test_art_6_14_split_by_income_then_leftover_moves_to_you():
    # equal incomes: 132.50 each; partner's installment is 106, so 26.50 moves to you
    from loan_vs_stock.lifecycle import my_draagkracht

    mine = my_draagkracht(
        np.array([265.0]), np.array([0.5]), np.array([True]), np.array([106.0])
    )
    assert mine == pytest.approx([159.0])


def test_art_6_14_split_follows_income_ratio():
    # you earn 1/4 of the household income and the partner needs all of their part
    from loan_vs_stock.lifecycle import my_draagkracht

    mine = my_draagkracht(
        np.array([200.0]), np.array([0.25]), np.array([True]), np.array([150.0])
    )
    assert mine == pytest.approx([50.0])
