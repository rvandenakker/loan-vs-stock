# loan-vs-stock

## What this project is
Reinier (first-year Econometrics & Economics, Erasmus) is studying what a Dutch DUO student loan really costs and whether investing it gives a financial head start. Results will be published on GitHub and discussed in a LinkedIn post, so every modelling choice must be one he can defend himself, without AI, in an interview. The scope is a modal hbo graduate without wealthy parents, not Reinier's own situation (he does a wo double bachelor in economics and econometrics). This is research, not financial advice: never phrase outputs as a recommendation to borrow or invest.

## How to work with Reinier
- Talk to him in Dutch. Code, comments, docstrings and commit messages in English.
- Modelling decisions are his. When a choice materially changes the results (income model, data source, horizon, how partners are treated, which metric counts as "head start"), stop and present 2–3 options with their trade-offs and your recommendation, then wait for his pick. Record the outcome in `DECISIONS.md` (decision, options, his choice, why).
- Routine implementation choices (file layout, helper names, plot styling) are yours: decide, note them briefly in `DECISIONS.md`, and keep going.
- Explain the why behind each piece. Show concrete numbers or small arrays for each step rather than abstract descriptions; that is what makes things click for him.
- After finishing each module, give him three short prediction questions about it (for example: "with income €60k and debt €40k, does this person pay draagkracht or the statutory amount?"). He answers them himself before the next module starts. Don't answer them for him.
- He likes direct answers with specific numbers. Push back when something he proposes is statistically weak.

## Conventions (keep the existing style)
- Use `uv` (`uv add`, `uv run`), never pip. Packaged `src/loan_vs_stock/` layout. Ruff check + format must pass. Tests with pytest.
- All rates and returns are fractions (0.027, not 2.7). Convert only at input/output.
- Monthly growth is `(1 + annual_rate) ** (1/12)`. Deposits happen at the start of the month, then growth.
- Simulations are vectorised over paths: arrays shaped `(n_paths, n_years)`, no Python loop over paths.
- Every random source gets its own seed. Never reuse a seed across sources (it silently correlates them).
- Constants live at the top of `__init__.py` with a comment; no magic numbers in functions.
- `plots.py` only draws. All numbers come from functions elsewhere.
- Currency and real/nominal are explicit in every column name (`sp500_usd`, `sp500_eur`, `msci_world_eur`).
- Every model input is a user-settable parameter in one frozen `ModelConfig` (`config.py`), with a comment per field. Functions get values from the config or as arguments, never from hidden constants. The borrowing period is its own parameter, separate from the study duration.
- Code must read easily for someone else: clear names, short functions, English comments that explain the why, not the what.
- Stock returns are never drawn independently of the interest rate: use (return, rate) pairs per historical year (DECISIONS.md D1).
- Final euro outcomes are real (CPI-deflated) unless the column name says `_nominal`.
- A strategy comparison always shows all three strategies: don't borrow / borrow + save / borrow + invest (D3).

## Data rules
- Raw files go in `data/raw/` and are never edited by hand. Download or cleaning steps are scripts, so results can be reproduced.
- Record every source in `data/SOURCES.md`: name, URL, date downloaded, what the series is (price or total return, nominal or real, currency).
- Facts about DUO, tax or mortgage rules must be checked on an official source (duo.nl, rijksoverheid.nl, Nibud) before use, and the URL goes in `data/SOURCES.md`. If a rule can't be verified, stop and say so instead of guessing.

## Known check values (tests must keep these true)
These test the mechanics (compounding, timing), not realism, so they stay valid with the new defaults.
- €10,000 at 2.70% for 12 months → €10,270.00 (DUO's own example)
- €1,200/month for 5 years borrowing, then k years at 2.7%: k=4 → €85,772; k=5 → €88,087; k=10 → €100,639
- Stock returns equal to the DUO rate with zero volatility → net result 0 on every path
- Damodaran S&P 500 1928–2025: mean ≈ 0.1185, std ≈ 0.194

## Keeping track
- `CAVEATS.md` lists every assumption, look-ahead and doubtful case. Whenever code adds or changes an assumption, update it in the same step, and mention new caveats in the session recap.
- `PLAN.md` is the task checklist. Create it at the start, update it as items finish, and keep it honest: an item is done only when its tests pass.
- Before the first tool call of a session, say in one line what you are about to do. End each session with a short recap: what was done, what was found, what you need from Reinier.

## Stops
- Do stop when: a modelling decision is needed (see above), a data source has to be chosen, or a rule can't be verified.
- Don't stop to ask about things that don't block the rest of the work; carry on with what doesn't depend on the answer.
- Never push to a remote, never delete anything in `data/raw/`, and only commit when Reinier asks.
