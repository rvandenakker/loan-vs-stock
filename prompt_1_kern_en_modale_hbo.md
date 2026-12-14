Read CLAUDE.md first; it has the working rules for this project.

## Context
This repo already has Levels 1–4 of a DUO-loan-vs-stocks model: DUO debt growth, historical backtests over every start year, and a vectorised Monte Carlo (`montecarlo.py`) with normal and bootstrap returns and a random-walk DUO rate that resets every 5 years after studying (`make_rate_paths`). What's missing is the repayment phase. Right now the model assumes debt just grows and is compared to the portfolio, which is not how DUO works.

## The research question
Can a Dutch hbo student without wealthy parents, who will earn around a modal income, get a financial head start by borrowing from DUO and investing it, and what does that cost when they want to buy a house?

Reinier already made five modelling decisions (D1–D5 in `DECISIONS.md`); build on them, don't reopen them:
- D1: equity is modelled as an excess return over the interest rate. Stock return and rate are drawn as a pair per historical year (block bootstrap), never independently.
- D2: box 3 is three scenarios: no tax / current deemed-return system / actual-return system from 2028, with the DUO debt as a deductible debt.
- D3: always compare three strategies: don't borrow / borrow + savings account / borrow + invest.
- D4: basisbeurs, interest-bearing loan and collegegeldkrediet are separate components the user can combine.
- D5: every input is a parameter in one `ModelConfig`; the borrowing period is separate from the study duration (default hbo: 4 years). Code is readable, with English comments that explain the why.

Three effects pull against each other, and the model has to show all three:
1. Investment return on the borrowed money.
2. The built-in insurance: repayment depends on income (draagkracht), and debt left after the repayment period is written off. For low or modal incomes the loan is partly a grant.
3. The mortgage penalty: lenders use the statutory monthly amount (wettelijk maandbedrag), not what you actually pay under draagkracht, which lowers how much you can borrow for a house. Repaying DUO from the portfolio before buying removes the penalty but may mean selling in a bad year.

## Work in this order

**1. Explore.** Read the existing code and tests, run `uv run pytest`, and write `PLAN.md` with the steps below. Report anything in the current code that will get in the way.

**1b. Config.** Move all inputs into one frozen `ModelConfig` (D5) and make the existing run functions take it. The existing check-value tests must stay green.

**2. Asset returns and rates in euros.** Build one function that returns a DataFrame indexed by year with annual nominal total returns in EUR, one column per asset, plus the matching interest rate (NL 5-year government bond yield, or the long yield as a logged proxy) and Dutch CPI inflation, so excess and real returns can be computed per year (D1). Assets:
- `sp500_eur`: the Damodaran S&P 500 series converted from USD using the EUR/USD exchange rate: `(1 + r_usd) * (1 + fx_change) - 1`, where `fx_change` is the change in euros per dollar.
- `world_eur`: a global equity index (MSCI World or ACWI) in EUR.
- `europe_eur`: a European equity index in EUR.
- `gold_eur`: gold in EUR (no dividend, a different kind of bet; say so in the output).
Candidate source for long paired series: the Jordà-Schularick-Taylor Macrohistory database (equity total return and long rate per country, including NL). Before EUR existed (pre-1999) there is no EUR/USD rate, and a long free global-index series may be hard to find. Investigate what's available, then stop and give Reinier the options (for example a DEM-based synthetic rate, or starting the series later) before building. Adding another asset later must be one extra column, nothing else. Write a test for the currency conversion with a hand-computed value. Replace the hand-picked `DUO_STD = 0.008` with a value estimated from the yearly changes of the historical rate series.

**2b. Funding components (D4).** Verify on duo.nl the current monthly amounts and maxima for basisbeurs (living at home / away), the loan and collegegeldkrediet, the period over which you can borrow, and when the basisbeurs turns into a gift. Model each as its own monthly cash-flow array; the user switches components on and picks amounts and the borrowing period. Note aanvullende beurs as an open question for Reinier.

**2c. Box 3 (D2).** Verify on belastingdienst.nl / rijksoverheid.nl: tax-free allowance, deemed returns for savings / other assets / debts, the debt threshold, the rate, and the current status of the actual-return system from 2028. Implement the three regimes as a parameter. Test: regime "none" reproduces the untaxed result exactly.

**3. DUO repayment rules (SF35).** Verify each rule on duo.nl and log the URLs: length of the aanloopfase, how the statutory monthly amount is calculated and when it is recalculated (at each 5-year rate reset), draagkracht (4% of income above the exemption, single vs. with partner, which year's income counts, and whether that income is the verzamelinkomen including box 3, because then the portfolio itself raises the repayment), and write-off after 35 years. Implement repayment vectorised over paths, reusing `make_rate_paths`. Tests at minimum:
- income far above the exemption → pays the statutory amount and debt reaches 0 within 35 years
- income below the exemption → pays 0 and everything left is written off
- rate fixed at 2.7%, high income → total paid matches a hand-computed annuity

**4. Income paths.** Reinier decides the income model. Prepare 2–3 options (for example a deterministic age profile for hbo graduates from CBS, the same profile with lognormal shocks, shocks correlated with equity returns), and say which data source each needs. Also prepare how a fiscal partner could be modelled, since partner income changes draagkracht a lot. Then stop for his choice.

**5. Mortgage capacity.** Find the current rule for how the DUO monthly amount reduces the maximum mortgage (Nibud / lender guidance; check the 2024 change to the monthly amount on the remaining debt times a rate-dependent factor) and log the source. Model a house purchase at an age Reinier chooses, with and without repaying DUO from the portfolio first.

**6. Results.** Before building outputs, propose to Reinier how to define "head start" (for example net worth at age 35, effective interest rate paid on the loan, or maximum house budget) and let him choose. All euro outcomes are in real terms (deflated with Dutch CPI) unless a column says otherwise. Then compare, per scenario (single / with partner, per asset, per box 3 regime, for all three strategies from D3): the effective interest rate distribution, the chance of ending worse off, and the mortgage effect.

**7. Plots and README.** One clear chart per finding, with assumptions in the caption. The README lists every assumption from `DECISIONS.md` and the limits of the model in plain language.

Done means: all tests pass, Ruff is clean, `PLAN.md` has every item ticked or marked blocked with the reason, and Reinier has answered the prediction questions for each module.
