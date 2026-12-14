# Decisions

Every modelling choice that changes the results, with the options that were on the table and why Reinier picked one.
Routine implementation choices are listed at the bottom.

## Modelling decisions

### D1. Equity returns are modelled as excess returns over the interest rate (2026-12-14)
- **Options:** (a) bootstrap (stock return, interest rate) as a *pair* per historical year, so the model measures the
  premium over the DUO rate; (b) everything in real terms with the rate modelled separately; (c) keep nominal stock
  returns drawn independently of a DUO rate that starts at 2.7%.
- **Choice:** (a), preferably as a block bootstrap.
- **Why:** the DUO rate is the 5-year Dutch government bond yield. The 1928–2025 nominal stock returns include
  high-inflation decades when that yield was 8–10%. Pairing them with a 2.7% rate overstates the advantage.
  Borrowing from DUO and investing is a leveraged bet on the equity premium over that yield. That premium is the
  quantity to model.
- **Extension:** more assets than the S&P 500: a global index, European equities, gold. Adding an asset must be one
  extra column.
- **Known limitation:** long series usually only have the 10-year (long) yield, not the 5-year. If used, that proxy is
  logged in `data/SOURCES.md`.

### D2. Box 3 is modelled as scenarios (2026-12-14)
- **Options:** (a) three regimes: no tax / current deemed-return system / actual-return system from 2028; (b) current
  system only; (c) ignore box 3.
- **Choice:** (a). The DUO debt counts as a deductible debt in box 3.
- **Why:** the whole horizon falls after 2028, and the 2028 system is not final yet. Above the tax-free allowance,
  box 3 costs roughly as much per year as the spread the strategy is trying to earn. The scenarios show how much the
  conclusion depends on tax policy.

### D3. Three strategies are always compared (2026-12-14)
- **Options:** (a) don't borrow / borrow + savings account / borrow + invest; (b) don't borrow vs borrow + invest only.
- **Choice:** (a).
- **Why:** borrowing + saving captures the risk-free part (cheap rate, income-dependent repayment, write-off).
  Borrowing + investing adds the equity premium on top. Without the middle strategy you can't tell which effect
  creates the head start.

### D4. Each DUO funding component is separate and combinable (2026-12-14)
- **Options:** (a) one fixed monthly amount (€1,200 × 5 years, as in Levels 1–4); (b) round scenarios (€500, €1,000);
  (c) separate components the user can switch on and combine.
- **Choice:** (c): basisbeurs (a grant if you graduate), interest-bearing loan, collegegeldkrediet. Amounts and maxima
  must be verified on duo.nl.
- **Why:** the components behave differently. Only the loan and collegegeldkrediet carry interest and count for
  repayment; the basisbeurs is a gift on condition of graduating. €1,200/month is probably above the DUO maximum.

### D5. Every model input is a user-settable parameter (2026-12-14)
- **Choice:** all inputs live in one documented config (`ModelConfig`), with sensible defaults, so other people can
  play with the model without editing code. The borrowing period is its own parameter, separate from the study
  duration. Default study duration for hbo: 4 years.
- **Why:** the project will be published. Readers should be able to test their own situation and check how sensitive
  the results are.

### D6. "Head start" = net worth at age 35, in today's euros (2026-12-14)
- **Options:** net worth at age 35; net worth at the end of the loan (age 59); effective interest rate; maximum house budget.
- **Choice:** net worth at age 35. After that the horizon is too long to say anything useful.
- **How the debt counts:** reported two ways. (a) On paper: account minus the full DUO debt. (b) At value: account
  minus today's value of the payments you will really make (discounted at your own DUO rate). Whoever repays
  everything gets the same number both ways. The gap is what the write-off is already worth at 35.
- **Why both:** Reinier expected the write-off to be insurance for an unlucky tail. The model shows that for start
  incomes around €40k it is worth about €14k at age 35 (median), and for €30k almost the whole debt. So it is a
  central effect for the target group, not only a tail. Showing only (a) would hide it.

### D7. Income = CBS career profile of hbo-bachelor graduates (2026-12-14)
- **Options:** (A) CBS age/experience profile + luck; (B) start income as scenarios; (C) A plus a partner.
- **Choice:** A. CBS 83815NED, median hourly wage of hbo-bachelors 0–5 and 10 years after leaving, taken from the
  points all measured in 2024, so the profile shows career growth without wage inflation.
- **How it becomes income:** hourly wage × `hours_per_week` (36) × 52 × (1 + 8% holiday pay), moved to each calendar
  year with 3% wage growth, plus permanent lognormal shocks (std 0.05). After 10 years: +1% real per year until 50.
- **What it changed:** the full-time median graduate earns ~€47k at the start and ~€82k at 32 (today's euros), pays
  the statutory amount, and almost never gets a write-off (mean value at 35: €261). The head start is then almost
  entirely the investment return. Part-time work brings the write-off back (CAVEATS.md M1).

### D8. The debt at 35 is shown in three parts (2026-12-14)
- on paper / still to pay / written off later, in today's euros. On paper = still to pay + written off later, exactly.
- Net worth at 35 counts only what you will still pay as debt.

### D9. 36 hours a week is the default (2026-12-14)
- **Options:** 36 h as default; fixed scenarios of 36 / 32 / 24 h.
- **Choice:** 36 h default (`hours_per_week`). Other hours stay available as a parameter; the strong effect of part-time
  work is recorded in CAVEATS.md M1.

### D10. Partner = CBS share of people living as a couple, per age (2026-12-14)
- **Options:** (a) share of people with a partner by age decides who has one; (b) everyone has a partner with income
  as a fixed % of their own; (c) both from CBS.
- **Choice:** (a), kept simple. CBS 86411NED (1 January 2025): living as a couple at 25: 30%, 30: 58%, 35: 69%, then
  ~71%. Each path draws one number u and has a partner from the first age where the share passes u.
- **Partner income:** simple assumption, partner earns the same as you (`partner_income_ratio = 1.0`), with your luck.
- **What it changed:** with a partner DUO counts the joint income, so the higher exemption (143%) doesn't make up for
  it: the write-off shrinks further (36 h: mean value at 35 from €261 to €83; 24 h: from €5,613 to €1,766).

### D11. Partner debt: use the worst case for the borrower (2026-12-14)
- **Reinier's rule:** if the worst case still looks favourable, that is enough to know.
- **Worst case = the partner has NO DUO debt** (`partner_debt_share = 0`): the partner's income then counts fully
  towards your repayment. If the partner also has a debt, the joint draagkracht is split (art. 6.14) and you pay
  less, which is better for the borrower. At 36 h: write-off €83 (0%) vs €124 (100%); world median €23,453 vs €23,582.
- Reinier first said "every fiscal partner also borrowed", meaning it as the worst case; that turns out to be the
  best case, so the default stays at 0%.

## Provisional choices (made by Claude so the model runs; Reinier to confirm or change)
Reinier asked to skip the fixed-value phase and build the full model straight away (2026-12-14).
These choices were needed to get there. Each one is a config field, so it can be changed without code.
- **P1. Data source: JST Macrohistory R6, 1950–2020** (`history_start`, `history_end`). This was option A of the three
  presented. 1950 skips the world wars and hyperinflations. JST stops in 2020, so 2021–2025 (zero rates, the 2022 bond
  crash) are missing.
- **P2. World and Europe indices are GDP-weighted** (previous year's GDP in USD), because JST has no market caps. This
  is not MSCI World. US weight is lower than in MSCI, so `world_dev_eq_eur` underweights the best market of the sample.
- **P3. Rate changes are demeaned** (`demean_rate_changes=True`). Without this, the sample's fall from 3.3% to −0.4%
  becomes a built-in −2pp trend over 40 years. Rate volatility is kept: std of yearly changes 1950–2020 = 0.0076, which
  confirms the old hand-picked 0.008.
- **P4. Rate is a random walk** (`rate_reversion=0`), as in Level 4, floored at 0 for DUO only.
- **P5. Savings rate = 5-year yield − 1pp, floored at 0** (`savings_spread`). Not checked against bank data.
- **P6. DUO payments come out of the account**; if it runs dry the rest comes from your own pocket and that amount
  grows at the savings rate. Net worth = account − debt − out-of-pocket.
- **P7. Statutory amount recomputed at the start of the aflosfase and at every 5-year rate reset.** duo.nl doesn't
  say when it is recomputed.
- **P8. (Replaced by D7.) Income placeholder**: start €40,000 in the first year after studying, +3.5% nominal per year, permanent
  lognormal shocks with std 0.05; exemption grows 3% per year. This drives the write-off result, so it is the most
  important open decision.
- **P9. Reporting**: inflation 2% to convert to today's euros.
- **P10. (Decided, see D11.)** Share of partners who also have a DUO debt.

## Open (waiting for Reinier)
- Confirm or change P1–P9 above.
- Income model, partner treatment, definition of "head start" (prompt 1, steps 4 and 6).
- Whether aanvullende beurs is in scope, and how to treat the risk of not graduating (basisbeurs turning into a loan).

## Routine implementation choices
- `ModelConfig` is a frozen dataclass in `src/loan_vs_stock/config.py`. A frozen config can't be changed by
  accident halfway through a run; use `dataclasses.replace(cfg, field=value)` to make a variant. The old module
  constants in `__init__.py` are replaced by `DEFAULT_CONFIG`.
- The Level 1–4 code keeps its function signatures (the check-value tests rely on them). The run functions in
  `__init__.py` take a config instead of reading globals.
- New modules: `history.py` (JST → EUR), `markets.py` (block bootstrap, rate paths), `income.py`, `lifecycle.py`
  (month-by-month SF35 engine for all paths and strategies at once), `results.py` (summaries, no plotting).
- The lifecycle loop runs over months (492) and is vectorised over paths, like `simulate_paths`.
- Default funding = DUO maxima Sep–Dec 2026: loan €315.17 + collegegeldkrediet €224.50 per month.
- Figures: `uv run loan-vs-stock-plots` (`report.py`) computes, `plots.py` only draws; PNGs go to `figures/`.
  Chart text is in Dutch (audience: LinkedIn/NL readers), code stays English. Colors: slots 1–2 of the reference
  palette (blue/orange). `scenarios.py` holds `load_inputs` + `run_scenario` so scenarios reuse the loaded data.
