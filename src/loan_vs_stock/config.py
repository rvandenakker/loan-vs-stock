"""All model inputs in one place.

Every number the model uses lives here as a field with a default, so anyone can
try their own situation without touching the code:

    from dataclasses import replace
    from loan_vs_stock.config import DEFAULT_CONFIG

    my_config = replace(DEFAULT_CONFIG, loan_monthly=500, borrowing_years=3)

The config is frozen: it can't be changed halfway through a run by accident.
`replace` makes a new copy with the fields you name changed.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelConfig:
    # --- Timeline (all in whole years) ---
    # years you receive studiefinanciering (enrolled); max 4 nominal + 3 leenfase = 7 for hbo.
    # The DUO rate floats yearly during these years and gets locked after them.
    study_years: int = 4
    # years you borrow and invest; can be shorter than study_years, never longer
    # (you can only borrow from DUO while you are enrolled)
    borrowing_years: int = 4
    # years the debt and portfolio keep running after borrowing stops
    years_after_borrowing: int = 10

    # --- Repayment phase (SF35, duo.nl terugbetalingsregels) ---
    # repayment starts 2 years after studiefinanciering stops; interest runs in between
    aanloop_years: int = 2
    repayment_years: int = 35  # aflosfase; whatever is left after it is written off
    draagkracht_share: float = 0.04  # you pay at most 4% of income above the exemption
    # income from this many years earlier counts (the peiljaar)
    peiljaar_lag: int = 2

    # --- Funding (euros per month while borrowing) ---
    # DUO maxima Sep-Dec 2026 for hbo/wo (duo.nl bedragen). Kept fixed in euros, not indexed.
    loan_monthly: float = 315.17  # interest-bearing DUO loan (rentedragende lening)
    # collegegeldkrediet, same interest as the loan
    tuition_credit_monthly: float = 224.50

    # --- Starting position ---
    start_debt: float = 0.0  # DUO debt you already have at the start
    start_portfolio: float = 0.0  # money already invested at the start

    # --- DUO interest rate ---
    # DUO rate in the first year, as a fraction (2027: 2.70%)
    duo_start_rate: float = 0.027
    # Yearly change of the market rate (std of a random walk). Hand-picked placeholder,
    # to be estimated from historical bond yields (prompt 1, step 2).
    duo_rate_std: float = 0.008
    # after studying, the rate is fixed for this many years, then reset
    rate_lock_years: int = 5
    # 0 = random walk (Level 4 style). >0 pulls the rate back to long_run_rate each year.
    # PROVISIONAL default, Reinier to decide (DECISIONS.md, open items).
    rate_reversion: float = 0.0
    long_run_rate: float = 0.03  # only used when rate_reversion > 0
    # savings account pays the 5-year yield minus this, floored at 0 (assumption, not verified)
    savings_spread: float = 0.01

    # --- Markets from history (DECISIONS.md D1) ---
    # first year of history to draw from (skips the world wars)
    history_start: int = 1950
    history_end: int = 2020  # last year in JST R6
    block_years: int = 5  # length of a block in the block bootstrap
    # remove the average yearly rate change of the sample, so history's trend isn't repeated
    demean_rate_changes: bool = True
    inflation: float = 0.02  # used to turn final euros into today's euros (ECB target)

    # --- Income (DECISIONS.md D7: CBS career profile of hbo-bachelor graduates) ---
    income_model: str = "cbs_profile"  # "cbs_profile" or "simple"
    # CBS study field: Totaal, Economie, Techniek, Onderwijs, Gezondheidszorg, ...
    study_field: str = "Totaal"
    hours_per_week: float = (
        36.0  # paid hours; DUO counts actual income, so part-time matters
    )
    # CBS doesn't say whether its hourly wage includes holiday pay; we assume it doesn't
    holiday_pay: float = 0.08
    wage_growth: float = (
        0.03  # general nominal wage growth per year (moves the profile in time)
    )
    # real career growth per year after the last CBS point (10 years), until the peak age
    career_growth_after_profile: float = 0.01
    career_peak_age: int = 50  # after this age income only follows general wage growth
    # "simple" model only: start income and its nominal growth
    start_income: float = 40_000.0
    income_growth: float = 0.035
    # std of yearly permanent log shocks; 0 = no luck at all (not estimated from data)
    income_shock_std: float = 0.05
    # --- Partner (DECISIONS.md D10) ---
    # "cbs_share": a path gets a fiscal partner once the CBS share of people living as a couple at
    # that age passes the path's own random number (30% at 25, 58% at 30, 69% at 35).
    # "none": always single. "always": partner from the first working year.
    partner_model: str = "cbs_share"
    # partner income as a share of your own (same luck); 1.0 = partner earns what you earn
    partner_income_ratio: float = 1.0
    # share of partners who also have a DUO debt (of the same size as yours). Then the joint
    # draagkracht is split by income (WSF 2000 art. 6.14). 0 = worst case for the borrower (D11).
    partner_debt_share: float = 0.0
    # DUO exemption (draagkrachtvrije voet) for repayment year 2027 (duo.nl berekening-maandbedrag)
    exemption_single: float = 28_405.73
    exemption_partner: float = 40_620.19
    exemption_growth: float = 0.03  # follows the minimum wage, which follows wages
    exemption_base_year: int = 2027  # year the amounts above belong to
    first_study_year: int = 2027  # calendar year of year 0 in the simulation

    # --- Reporting ---
    start_age: int = 18  # age in the first study year
    # age at which net worth is also reported (end of loan is always reported)
    report_age: int = 35

    # --- Historical backtest ---
    start_year: int = 2015  # first calendar year of stock returns for a single replay

    # --- Monte Carlo ---
    n_paths: int = 10_000  # number of simulated futures
    stock_seed: int = 42  # seed for stock returns
    # seed for DUO rates; must differ from stock_seed (see CLAUDE.md)
    rate_seed: int = 7
    market_seed: int = 2027  # seed for the block bootstrap of history
    income_seed: int = 11  # seed for income shocks
    partner_seed: int = 13  # seed for who gets a partner when
    partner_debt_seed: int = 17  # seed for whose partner also has a DUO debt

    def __post_init__(self) -> None:
        # Catch impossible inputs early, instead of getting strange numbers later.
        if self.borrowing_years < 1:
            raise ValueError("borrowing_years must be at least 1")
        if self.borrowing_years > self.study_years:
            raise ValueError(
                "borrowing_years can't exceed study_years: DUO only lends while you are enrolled"
            )
        if self.years_after_borrowing < 0:
            raise ValueError("years_after_borrowing can't be negative")
        if self.income_model not in ("cbs_profile", "simple"):
            raise ValueError("income_model must be 'cbs_profile' or 'simple'")
        if self.partner_model not in ("cbs_share", "none", "always"):
            raise ValueError("partner_model must be 'cbs_share', 'none' or 'always'")
        seeds = [
            self.stock_seed,
            self.rate_seed,
            self.market_seed,
            self.income_seed,
            self.partner_seed,
            self.partner_debt_seed,
        ]
        if len(set(seeds)) != len(seeds):
            raise ValueError(
                "every random source needs its own seed, or the sources get correlated"
            )

    @property
    def interest_bearing_monthly(self) -> float:
        """Total borrowed per month that carries DUO interest (and gets invested)."""
        return self.loan_monthly + self.tuition_credit_monthly

    @property
    def repayment_start_year(self) -> int:
        """Simulation year in which the aflosfase begins."""
        return self.study_years + self.aanloop_years

    @property
    def lifecycle_years(self) -> int:
        """Studying + aanloopfase + aflosfase: the whole life of the loan."""
        return self.repayment_start_year + self.repayment_years

    @property
    def total_years(self) -> int:
        """Length of the Level 1-4 simulation (borrowing + holding)."""
        return self.borrowing_years + self.years_after_borrowing


DEFAULT_CONFIG = ModelConfig()
