# PLAN

Checklist for prompt 1 (core model + modal hbo graduate). An item is done only when its tests pass.

## 1. Explore
- [x] Read code and tests; `uv run pytest` passes (5 tests at start)
- [x] Ruff check + format clean (was: 1 unused import, 8 files unformatted; fixed)
- [x] Issues found in current code (see bottom)

## 1b. Config (D5)
- [x] `ModelConfig` in `config.py`, borrowing period separate from study duration
- [x] Run functions in `__init__.py` take a config
- [x] Tests: old check value through config, seeds must differ, frozen config

## 2. Asset returns + rates in EUR (D1)
- [x] Investigate sources (JST R6, MSCI, Damodaran)
- [x] Provisional choice JST R6 1950–2020 (DECISIONS.md P1); Reinier to confirm
- [x] Loader → DataFrame per year: asset returns in EUR (NL, US, Europe, developed world), NL rate, NL inflation (`history.py`)
- [x] Test: currency conversion with a hand-computed value
- [x] Paired block bootstrap of (excess returns, rate changes) (`markets.py`)
- [x] Rate volatility from data: 0.0076 (confirms 0.008); sample trend removed (P3)
- [ ] Gold: not in JST, needs another source
- [ ] Extend 2021–2025

## 2b. Funding components (D4)
- [x] Amounts verified on duo.nl (see `data/SOURCES.md`)
- [ ] Monthly cash-flow arrays per component (basisbeurs, aanvullende beurs, loan, collegegeldkrediet, leenfase)
- [ ] **OPEN: Reinier: is aanvullende beurs in scope; how to treat the risk of not graduating**

## 2c. Box 3 (D2)
- [ ] Verify 2026 parameters on belastingdienst.nl (only secondary sources so far)
- [ ] Three regimes; test "none" reproduces the untaxed result

## 3. DUO repayment (SF35)
- [x] Verify aanloopfase, rate fixing, aflosfase, write-off (SOURCES.md)
- [ ] Verify whether box 3 income counts in the verzamelinkomen
- [x] Vectorised repayment + write-off (`lifecycle.py`); tests: high income clears debt, below exemption all written off, fixed-rate total = annuity, draagkracht cap, account at DUO rate → 0, IRR
- [x] Three strategies (save / each asset / don't borrow = 0) and effective rate (IRR)

## 4. Income paths
- [x] Reinier chose CBS profile (D7); `income.py` + `scripts/download_cbs_wages.py`; tests (diagonal, interpolation, hand values)
- [x] Partner: CBS couple share by age (D10), tests
- [x] Hours: 36 h default (D9)
## 5. Mortgage capacity
## 6. Results
- [x] Head start = net worth at 35 (D6), debt on paper and at value (`net_worth_at_age`, tests)
- [x] Debt at 35 in three parts (D8), identity test
- [x] `CAVEATS.md` started
- [x] JST file in `data/raw/` (downloaded by Reinier, sha256 c1bb91fe…)
## 7. Plots + README
- [x] `uv run loan-vs-stock-plots`: 4 figures with explanation + assumptions (`report.py`, `plots.py`), saved in `figures/`
- [ ] README

## Issues in the existing code
- `make_rate_paths` is a random walk without mean reversion, floored at 0: after 15 years the spread is about ±3.4pp and the floor pushes the mean up.
- Bootstrap draws single years (`make_bootstrap_returns`), so it loses serial correlation, and it draws stocks independently of rates.
- `data/histretSP.xls` lives in `data/`, not `data/raw/` as CLAUDE.md requires.
- `simulate_loan` / `simulate_portfolio` loop per month in Python and read the column name `"SP500"` hard-coded; the asset loader will need a column argument.
