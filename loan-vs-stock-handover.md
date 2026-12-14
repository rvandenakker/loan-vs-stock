# Handover: loan-vs-stock (DUO student loan vs S&P 500)

## Goal
Reinier is writing a Python program to learn what you get from taking a DUO student loan (low rate) and investing it in stocks. **It's research/learning, not financial advice.** From Dec 2026 the project moves to a research phase built with Claude Code, aimed at GitHub + a LinkedIn post (see "Next phase").

## How to help him (important)
- He learns **by doing**. Don't send reading lists. Give hints, point to the concept, ask Socratic questions — but see next point.
- **When he's stuck and says "vertel gewoon" / "help me met de code" / gets frustrated: give the answer/code directly, then explain the why in 2-3 lines.**
- New concepts: one small step at a time with what each step means, but don't drag ("mag wel ietsjes sneller"). Show concrete arrays/numbers per step.
- When tidying code: keep his style and his own explanations, English comments, not "AI-looking".
- Always explain **why**. Sanity checks as habit (check values, std=0 checks).
- Agreed rule for the Claude Code phase: Claude Code may write code, but **Reinier makes all modelling decisions** and must pass explain-back/prediction questions per module (fluency-illusion risk; AMSA/trading interviews are pen-and-paper).
- Setup: MacBook (Apple Silicon), VS Code + Ruff, **uv** (never pip), packaged `src/` layout. Speaks Dutch (sometimes English).

## Project structure (current)
```
loan-vs-stock/
├── data/histretSP.xls          # Damodaran annual returns (raw)
├── returns_different_start_years.csv  # Level 3 output, committed on purpose
├── src/loan_vs_stock/
│   ├── __init__.py             # constants + run_single_start / run_backtest / run_montecarlo; main() picks one
│   ├── data.py                 # load + clean the returns
│   ├── simulate.py             # grow_one_month (works on arrays too), simulate_loan, simulate_portfolio
│   ├── backtest.py             # simulate_many_years, summarize_positive_years
│   ├── montecarlo.py           # make_random_returns, simulate_paths, summarize_paths, make_rate_paths, make_bootstrap_returns
│   └── plots.py                # plot_startyear_returns, plot_montecarlo (normal vs bootstrap histograms)
└── tests/test_simulate.py (3) + tests/test_montecarlo.py (std=0 & rate=2.7% → net 0; shape)
```
Constants in __init__: MONTHLY_LOAN 1200, DUO_RATE 0.027, YEARS_STUDYING 5, YEARS_AFTER (currently 10), N_PATHS 10_000, DUO_STD 0.008.
Git: initial commit 2026-12-09 (Levels 1–3).

## Model choices
- Fractions everywhere. Monthly growth `(1+r)**(1/12)`. Deposit at start of month.
- Level 3: fixed 2.7% DUO rate for all historical start years.
- Level 4 stocks: normal(mean, std from history), years independent; alternative bootstrap `rng.choice(SP500, size=(paths, years), replace=True)`.
- Level 4 DUO rate: random walk market rate (shocks normal(0, 0.008), n_years−1 shocks + start column), cumsum, floored at 0; yearly while studying, then locked in blocks of `lock_years`=5 via lookup array `rate_year` + fancy indexing. Debt per path = `simulate_paths(rate_paths, MONTHLY_LOAN, YEARS_STUDYING)`. Rate seed (7) ≠ stock seed (42).
- σ 0.008 because biggest real jump (2023 0.46% → 2024 2.56%) ≈ 2.5σ.
- Rates and stocks drawn independently (stated assumption).

## Verified check values
- €10,000 at 2.70% 12 months → €10,270.00
- Debt 5 active + k passive at 2.7%: k=4 €85,772; k=5 €88,087; k=10 €100,639; k=15 €114,979
- S&P from 2015 (5+5) → ≈ €202,498; net ≈ +€114,410
- Level 3 (5+5, 89 start years): 4 negative (1928, 1965, 1999, 2000); best 1946 ≈ +€227,815; worst 1999 ≈ −€24,193; median ≈ +€71,374
- Historical S&P: mean 0.1185, std 0.194, skew ≈ −0.47 (sign inferred from bootstrap result), excess kurtosis 0.095
- Level 4, 5+10, normal + random rate: loss 8.1%, p5 −€13,726, median €146,128, p95 €557,753 (fixed rate ≈ 8% too → rate risk minor)
- Simulated debt spread (5+10, σ 0.008): p5 ≈ €74.8k, median ≈ €100.5k, p95 ≈ €143.8k
- Level 4, 5+10, bootstrap + random rate: loss 9.1%, p5 −€18,802, median €152,036, p95 €564,927 (SE of 8% at 10k paths ≈ 0.27pp → difference real)

## Lessons met so far
- Mask vs filter; tuple unpacking; list of dicts → DataFrame; OO matplotlib.
- Overlapping windows; survivorship bias; Monte Carlo, seeds, LLN, vectorisation, fancy indexing, `//` blocks, `np.where`, cumsum axis=1.
- Off-by-one n_years vs n_shocks (found via check value).
- Moments: mean/std don't describe shape; skew/kurtosis.
- Researched: housing vs stocks comovement (Jordà et al. 2017; Piazzesi 2025 "Housing Betas": negative until GFC, positive after; mechanism = credit/rates/inflation); sequence-of-returns risk (Bengen 1994).

## Next phase (decided 2026-12-14)
- **One repo**, shared core + two studies (avoids duplicating DUO rules; one GitHub link).
- Study 1: "Can a modal hbo'er without rich parents get a head start by investing the DUO loan, and what does it cost at house purchase?" Three effects: investment return; draagkracht + write-off as insurance/option; mortgage penalty (lenders use wettelijk maandbedrag).
- Study 2: "Generatieloterij" — historical replay per student cohort (counterfactual: today's SF35 rules on past markets), split outcome spread into equity / rate / currency.
- Global ETF added as an asset column (`world_eur`); S&P converted to EUR.
- Claude Code prompts delivered: CLAUDE.md (rules), prompt_1 (core + modal hbo), prompt_2 (generatieloterij). Built with Opus 5.5 prompting guidance: PLAN.md checklist, DECISIONS.md log, named stops (modelling/data decisions), no push/no deleting raw data.
- Quick numbers (€500/mnd 4 yrs hbo → €26.7k debt, wettelijk €98/mnd; €1,000/mnd → €53.5k, €196/mnd; draagkracht at modal €48k single ≈ €65/mnd). Mortgage rule of thumb ≈ €220 less mortgage per €1/month.
- Critical notes: topic itself is well-trodden (NOS, Financiële Student, Kamervragen 2021 where minister called it onverstandig); frame as research, not tip. Partner income can flip conclusions. For Reinier personally (high future income) the option is ~worthless.

## Facts (checked Dec 2026)
- DUO rate SF35: 0.46% (2023), 2.56% (2024), 2.57% (2025), 2.33% (2026), 2.70% (2027). Based on average 5-year Dutch government bond yield Oct–Sep. Yearly while studying; then fixed 5 years. Floor 0% (e.g. 0% from 2021).
- SF35 draagkracht 2027: 4% of income above exemption; exemption single without children €28,405.73 (= minimum wage in peiljaar), with partner / single parent €40,620.19 (143% WML). Peiljaar = income 2 years earlier. Remaining debt written off after 35 years. (duo.nl berekening-maandbedrag)
- Lenders use the wettelijk maandbedrag even under draagkracht (rijksoverheid.nl).
- Modal income 2026 ≈ €48,000 gross incl. holiday pay (CPB); 2027 ≈ €50,000.
- Box 3 actual-returns system planned from 1 Jan 2028 (not final — don't make it core).
