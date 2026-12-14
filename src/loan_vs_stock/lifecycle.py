"""The whole life of a DUO loan under SF35, for every path at once, month by month.

Timeline (simulation years, study_years=4 as example):
    years 0-3    studying: borrow every month, the DUO rate changes every January
    years 4-5    aanloopfase: no payments yet, interest keeps running, rate fixed for 5 years
    years 6-40   aflosfase (35 years): pay min(statutory amount, draagkracht) every month
    end          whatever debt is left is written off (kwijtgescholden)

Strategies (DECISIONS.md D3), all measured against "don't borrow" (net worth 0 by definition):
    borrow + save:    the borrowed money goes into a savings account
    borrow + <asset>: the borrowed money goes into that asset
DUO payments are taken out of the account. If the account runs dry, the rest is paid from your
own pocket; that money is tracked as `out_of_pocket` and grows at the savings rate, because it is
money you would otherwise have had in the bank. Net worth = account - DUO debt - out_of_pocket.
"""

from dataclasses import dataclass

import numpy as np

from loan_vs_stock.config import ModelConfig

MONTHS = 12
WORST_YEARLY_RETURN = -0.99  # a simulated year can't lose more than everything


@dataclass
class LifecycleResult:
    # (n_months,) euros received from DUO each month, same for every path
    borrowed: np.ndarray
    payments: np.ndarray  # (n_paths, n_months) euros paid to DUO each month
    written_off: np.ndarray  # (n_paths,) debt left at the end of the aflosfase
    # strategy -> (n_paths, n_years), nominal, end of each year
    net_worth: dict[str, np.ndarray]
    # (n_paths, n_years) DUO debt at the end of each year, nominal, before any write-off
    debt_by_year: np.ndarray


def monthly_growth(annual_rate: np.ndarray) -> np.ndarray:
    """Same convention as grow_one_month: (1 + annual_rate) ** (1/12)."""
    return (1 + np.maximum(annual_rate, WORST_YEARLY_RETURN)) ** (1 / MONTHS)


def annuity_payment(
    debt: np.ndarray, annual_rate: np.ndarray, months_left: int
) -> np.ndarray:
    """Monthly amount that pays off `debt` with interest in exactly `months_left` months.

    This is the wettelijk maandbedrag: 'what you must pay per month to repay the debt and the
    interest on it within the term' (duo.nl berekening-maandbedrag). Standard annuity:
        P = D * i / (1 - (1 + i) ** -n),   i = monthly rate
    With a 0% rate this becomes D / n, handled separately to avoid dividing by zero.
    """
    i = monthly_growth(annual_rate) - 1
    safe_i = np.where(i > 0, i, 1.0)  # dummy value where i == 0, replaced below
    with_interest = debt * safe_i / (1 - (1 + safe_i) ** -months_left)
    return np.where(i > 0, with_interest, debt / months_left)


def my_draagkracht(
    joint_draagkracht: np.ndarray,
    own_income_share: np.ndarray,
    partner_is_debtor: np.ndarray,
    partner_installment: np.ndarray,
) -> np.ndarray:
    """Your part of the household draagkracht, per path (WSF 2000 art. 6.14 lid 1).

    If your partner has no DUO debt, the whole joint draagkracht is yours.
    If your partner is also a DUO debtor:
      b. the joint draagkracht is split in proportion to your separate incomes;
      c. each uses their part for their own installment first, and what the partner has left
         over is added to yours (when yours is lower than your installment).
    Example: joint draagkracht 265/month, equal incomes, partner's installment 106:
      split 132.50 / 132.50; partner needs 106, so 26.50 moves to you -> yours is 159.
    """
    mine = joint_draagkracht * own_income_share
    partners = joint_draagkracht - mine
    leftover_from_partner = np.maximum(partners - partner_installment, 0)
    return np.where(partner_is_debtor, mine + leftover_from_partner, joint_draagkracht)


def simulate_lifecycle(
    cfg: ModelConfig,
    duo_rate: np.ndarray,
    account_returns: dict[str, np.ndarray],
    savings_rate: np.ndarray,
    income: np.ndarray,
    exemption: np.ndarray,
    own_income_share: np.ndarray | None = None,
    partner_is_debtor: np.ndarray | None = None,
) -> LifecycleResult:
    """Run the loan and every strategy's account through the full SF35 timeline.

    duo_rate, savings_rate, income and every account_returns entry: (n_paths, n_years).
    exemption: (n_paths, n_years) or (n_years,). Strategy names are the keys of account_returns.
    income is the household income DUO counts (you + partner).
    own_income_share: your share of that income (1 = single). partner_is_debtor: True where
    your partner has a DUO debt too. Both (n_paths, n_years); None = single / no partner debt.
    The partner's debt is assumed to be the same as yours, so their statutory amount is yours.
    """
    n_paths, n_years = duo_rate.shape
    if own_income_share is None:
        own_income_share = np.ones((n_paths, n_years))
    if partner_is_debtor is None:
        partner_is_debtor = np.zeros((n_paths, n_years), dtype=bool)
    # one exemption per path per year (a partner changes it); a single row is shared by all paths
    exemption = np.broadcast_to(exemption, (n_paths, n_years))
    n_months = n_years * MONTHS
    first_payment_month = cfg.repayment_start_year * MONTHS

    borrowed = np.zeros(n_months)
    borrowed[: cfg.borrowing_years * MONTHS] = cfg.interest_bearing_monthly

    debt = np.full(n_paths, cfg.start_debt, dtype=float)
    # wettelijk maandbedrag, set when the aflosfase starts
    statutory = np.zeros(n_paths)
    draagkracht = np.zeros(n_paths)
    payments = np.zeros((n_paths, n_months))

    accounts = {
        name: np.full(n_paths, cfg.start_portfolio, dtype=float)
        for name in account_returns
    }
    out_of_pocket = {name: np.zeros(n_paths) for name in account_returns}
    net_worth = {name: np.zeros((n_paths, n_years)) for name in account_returns}
    debt_by_year = np.zeros((n_paths, n_years))

    for month in range(n_months):
        year = month // MONTHS
        new_year = month % MONTHS == 0
        in_aflosfase = month >= first_payment_month

        if in_aflosfase and new_year:
            # Statutory amount: set at the start of the aflosfase and recomputed whenever the rate
            # is reset (every rate_lock_years). The recompute moment is our assumption: duo.nl
            # doesn't state it.
            years_since_lock_start = year - cfg.study_years
            if (
                year == cfg.repayment_start_year
                or years_since_lock_start % cfg.rate_lock_years == 0
            ):
                statutory = annuity_payment(debt, duo_rate[:, year], n_months - month)
            # Draagkracht is recalculated every calendar year from the peiljaar income
            peil = year - cfg.peiljaar_lag
            above_exemption = np.maximum(income[:, peil] - exemption[:, peil], 0)
            joint = cfg.draagkracht_share * above_exemption / MONTHS
            # the partner's debt equals yours, so their installment = min(statutory, their part)
            partner_part = joint * (1 - own_income_share[:, peil])
            draagkracht = my_draagkracht(
                joint,
                own_income_share[:, peil],
                partner_is_debtor[:, peil],
                np.minimum(statutory, partner_part),
            )

        # 1. the debt: new borrowing at the start of the month, then a month of interest
        debt = (debt + borrowed[month]) * monthly_growth(duo_rate[:, year])

        # 2. the payment at the end of the month: never more than what is still owed
        if in_aflosfase:
            payment = np.minimum(np.minimum(statutory, draagkracht), debt)
        else:
            payment = np.zeros(n_paths)
        debt = debt - payment
        payments[:, month] = payment

        # 3. every strategy's account: same deposit, its own return, then pays DUO
        pocket_growth = monthly_growth(savings_rate[:, year])
        for name, returns in account_returns.items():
            accounts[name] = (accounts[name] + borrowed[month]) * monthly_growth(
                returns[:, year]
            )
            from_account = np.minimum(payment, np.maximum(accounts[name], 0))
            accounts[name] -= from_account
            out_of_pocket[name] = out_of_pocket[name] * pocket_growth + (
                payment - from_account
            )

        if month % MONTHS == MONTHS - 1:  # end of the year: record net worth
            debt_by_year[:, year] = debt
            for name in account_returns:
                net_worth[name][:, year] = accounts[name] - debt - out_of_pocket[name]

    # the write-off happens after the last month, so the last year's net worth adds it back
    for name in account_returns:
        net_worth[name][:, -1] += debt

    return LifecycleResult(borrowed, payments, debt, net_worth, debt_by_year)


def value_of_remaining_payments(
    payments: np.ndarray, duo_rate: np.ndarray, year: int
) -> np.ndarray:
    """What the debt is really worth at the end of `year`: today's value of the payments still to come.

    Discounted at the path's own DUO rate. If you will repay everything, this equals the debt on
    paper. If part will be written off, it is lower: the gap is what the write-off 'insurance'
    is already worth at that moment.
    Example: debt EUR 30,000 on paper, but you will only ever pay EUR 15,000 in today's value
    -> value 15,000; the other 15,000 is a grant you just don't receive until the end.
    """
    first_month = (year + 1) * MONTHS
    future = payments[:, first_month:]
    # monthly DUO rate for every future month, then cumulative growth from now to each payment
    rates = np.repeat(duo_rate[:, year + 1 :], MONTHS, axis=1)
    growth_to_payment = np.cumprod(monthly_growth(rates), axis=1)
    return (future / growth_to_payment).sum(axis=1)


def effective_rate(
    borrowed: np.ndarray, payments: np.ndarray, iterations: int = 60
) -> np.ndarray:
    """Effective yearly interest rate per path: the IRR of the DUO cash flows.

    The rate x at which everything you received from DUO is worth exactly as much as everything you
    paid back. If you repay in full at a fixed 2.7%, x = 2.7%. A write-off makes x lower; if you
    pay nothing at all, x = -100% (the loan was a gift).
    Solved by bisection for all paths at once: the present value of the payments falls as x
    rises, so we keep halving the interval that contains the answer.
    Borrowing happens at the start of a month, payments at the end (same as the simulation).
    """
    n_months = borrowed.shape[0]
    t_in = np.arange(n_months) / MONTHS  # years at which money comes in
    t_out = t_in + 1 / MONTHS  # years at which payments go out

    low = np.full(payments.shape[0], -0.99)
    high = np.full(payments.shape[0], 1.0)
    for _ in range(iterations):
        mid = (low + high) / 2
        discount_in = (1 + mid[:, None]) ** -t_in
        discount_out = (1 + mid[:, None]) ** -t_out
        npv = (borrowed * discount_in).sum(axis=1) - (payments * discount_out).sum(
            axis=1
        )
        # npv < 0: payments are worth more than the loan at this rate, so the true rate is higher
        low = np.where(npv < 0, mid, low)
        high = np.where(npv < 0, high, mid)
    rate = (low + high) / 2
    return np.where(payments.sum(axis=1) == 0, -1.0, rate)


def value_of_write_off(
    written_off: np.ndarray, duo_rate: np.ndarray, year: int
) -> np.ndarray:
    """What the future write-off is worth at the end of `year`, discounted at the DUO rate.

    Together with value_of_remaining_payments this splits the paper debt exactly:
        debt on paper = value of what you still pay + value of what will be written off
    because the debt itself grows at the DUO rate. Paying less now means more debt at the end,
    and discounting that back at the same rate gives the same euros today.
    """
    rates = np.repeat(duo_rate[:, year + 1 :], MONTHS, axis=1)
    growth_until_end = np.prod(monthly_growth(rates), axis=1)
    return written_off / growth_until_end
