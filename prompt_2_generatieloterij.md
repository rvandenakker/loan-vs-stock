Read CLAUDE.md first. This builds on the shared core from the previous task (asset returns in EUR, DUO repayment rules, income paths). Reuse those modules; don't copy them.

## The question
Did your birth year decide whether borrowing from DUO and investing paid off? Replay real history for successive student cohorts: someone who started studying in 1990, 1991, … up to the last year the data allows. For each cohort use what actually happened in their years: actual equity returns (S&P 500 in EUR and the world index from the asset module), actual interest rates, and actual wage growth for the modal income path. The output shows how much of the result is the strategy and how much is the luck of when you were born.

## Important framing
The SF35 rules only exist since 2015, and older cohorts had different systems (basisbeurs, 15-year repayment). This study is a counterfactual: today's rules applied to the markets of the past. Say that explicitly in the code docstrings, the README and on every chart.

## Work in this order

**1. Explore and plan.** Check which shared modules exist and are tested, then add this study's steps to `PLAN.md`.

**2. Historical inputs.** Gather and log in `data/SOURCES.md`:
- the DUO interest rate per year where DUO publishes it; for earlier years the 5-year Dutch government bond yield is the natural proxy, since the DUO rate is based on it
- Dutch wage growth per year (CBS) to move the modal income path through time
- optionally Dutch house prices (CBS, from 1995), for the mortgage part
Before using a proxy or cutting the period short because data is missing, stop and show Reinier the options and what each does to the number of cohorts.

**3. Horizon.** History stops in 2025, so recent cohorts have short histories and the horizon limits how many cohorts there are (the same trade-off as Level 3: a longer horizon means fewer, more overlapping cohorts). Prepare a short table of horizon vs. number of cohorts and stop for Reinier's choice.

**4. Replay engine.** This is deterministic, not Monte Carlo: one path per cohort, built from the historical series. Shape it as `(n_cohorts, n_years)` arrays so the existing vectorised functions can be reused as is. Tests:
- a cohort with constant returns equal to the DUO rate and a high income → net result 0
- with the repayment phase switched off, the fixed 2.7% DUO rate and the USD S&P series, one cohort's result must match the existing Level 3 backtest for the same start year

**5. Results.** Per cohort, per asset: the outcome measure Reinier chose in the previous task, plus the effective interest rate paid. Then split the spread between cohorts into its sources: equity returns, interest rate, and currency (S&P USD vs. EUR). Re-run with one source held at its long-run average while the others vary. Two caveats must appear in the output and README: (1) cohorts overlap heavily, so ~19 cohorts are only about 1–2 independent observations; this is a descriptive story, not a statistical test; (2) the model is non-linear, so the one-at-a-time contributions don't add up to 100%; report the remaining interaction part explicitly.

**6. Plots and README.** The main chart is outcome against cohort start year with one line per asset and a line at zero. Mark the years where something visible happened (dotcom, 2008, euro introduction, zero-rate period 2021–2025) only if the data shows an effect there. Add the counterfactual warning to the chart itself, not only the README.

Done means: tests pass, Ruff is clean, `PLAN.md` is up to date, and Reinier has answered the prediction questions for each module.
