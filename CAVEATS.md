# Caveats

Every assumption, look-ahead and doubtful case in the model, so none get lost. Keep this up to date: when you add
an assumption to the code, add it here. Each item says where it lives (config field or file) and how much it
matters, as far as we know. Decisions Reinier made are in `DECISIONS.md`; this file is about weak spots.

Status: **open** (not checked), **checked** (looked at, effect known), **accepted** (known and deliberately kept).

## 1. Look-ahead and hindsight
| # | Caveat | Where | Effect | Status |
|---|---|---|---|---|
| L1 | "Still to pay" and "written off later" at age 35 use that path's own future income and rates. Per path the model knows the future; only across paths is there uncertainty. At 35 a real person doesn't know how much will be written off. | `debt_split_at_age` | The distribution over paths is fine; one path's number is not something you could know at 35 | accepted |
| L2 | Removing the average rate change uses the mean of the whole 1950–2020 sample. | `demean_rate_changes` | Small; deliberate, removes a −2pp trend over 40 years | accepted |
| L3 | The CBS profile compares different cohorts measured in 2024. It assumes a starter in 2031 follows the same career path as someone who left school in 2014. | `income.py` | Unknown; cohort effects (e.g. post-2008 starters) are mixed in | open |
| L4 | History 1950–2020 is known in hindsight to be a strong period for equities, and JST only covers countries that are rich today (survivorship). | `history_start`, JST | Excess returns 6.3–7.6% per year, likely above what you can expect going forward | open |

## 2. Rules that are assumed, not verified
| # | Caveat | Where | Effect | Status |
|---|---|---|---|---|
| R1 | When DUO recomputes the wettelijk maandbedrag: we assume at the start of the aflosfase and at every 5-year rate reset. | `lifecycle.py` | Matters for the mortgage penalty, not for payments under draagkracht | open |
| R2 | Jokerjaren (years you can skip paying) are not modelled. | – | Using them lowers payments, possibly raises the write-off | open |
| R3 | Whether box 3 income counts in the verzamelinkomen DUO uses. If it does, your own portfolio raises your DUO payment. | – | Could reduce the write-off for investors | open |
| R4 | The DUO rate in a year = the simulated 5-year yield of that year. Really it is the average of Oct–Sep before. | `markets.py` | Small timing difference | accepted |

## 3. Data
| # | Caveat | Where | Effect | Status |
|---|---|---|---|---|
| D1 | JST has the 10-year (long) yield, not the 5-year that sets the DUO rate. | `nl_rate` | Long yields are usually a bit higher; excess returns slightly understated | accepted |
| D2 | JST ends in 2020: no 2021–2025 (zero rates, 2022 bond crash, inflation spike). | `history_end` | Missing an important rate episode | open |
| D3 | Pre-1999 euro = guilder (synthetic). The guilder was strong; a DEM- or basket-based synthetic euro would give other currency returns. | `history.py` | Affects US and world returns in EUR before 1999 | accepted |
| D4 | World and Europe indices are GDP-weighted (JST has no market caps). Not MSCI World; the US is underweighted. | `ASSETS` | US did best in this sample, so `world_dev_eq_eur` is probably lower than MSCI | open |
| D5 | Unknown whether JST exchange rates are year averages or year-end values. Averages smooth currency returns. | `xrusd` | Could understate currency risk | open |
| D6 | CBS 83815NED is the MEDIAN hourly wage of graduates who work as EMPLOYEES. No self-employed, no unemployed, no career breaks. | `income.py` | Optimistic for the typical person | open |
| D7 | CBS doesn't say whether its hourly wage includes holiday pay; we add 8%. | `holiday_pay` | ±8% on income | open |
| D8 | Gold is not in JST. | – | Asset missing | open |

## 4. Modelling simplifications
| # | Caveat | Where | Effect | Status |
|---|---|---|---|---|
| M1 | **Hours worked.** The default is 36 hours a week, full-time. DUO looks at actual income, so part-time changes everything. At 24 h/week the write-off is worth ~€5.6k at 35, and at 16 h ~€20k (vs €0.3k at 36 h). | `hours_per_week` | **Very large**: the headline depends on it | open |
| M2 | Income shocks: permanent, lognormal, std 0.05 per year. Not estimated from data. | `income_shock_std` | Determines how many paths end up in write-off | open |
| M3 | Career after 10 years: +1% real per year until 50, then flat. Not from data. | `career_growth_after_profile`, `career_peak_age` | Affects payments after 35, so the write-off, not the account | open |
| M4 | Partner: CBS counts everyone living as a couple (married, registered or cohabiting). DUO only uses a *fiscal* partner, and not every cohabiting couple is one. Single parents (who also get the 143% exemption) are not modelled. | `make_partner_flags` | Overstates partners somewhat | open |
| M5 | Inflation 2%, wage growth 3%, exemption growth 3%: constant, not drawn from history. | config | Real wage growth of 1% a year is built in | open |
| M6 | Savings rate = 5-year yield − 1pp, floored at 0. | `savings_spread` | Drives the "borrow + save" result | open |
| M7 | DUO rate: random walk, floored at 0 for DUO only, no mean reversion. | `rate_reversion` | Wide rate spread after 20+ years | open |
| M8 | No ETF costs (TER, spreads) and no taxes yet (box 3). | – | Both reduce investment results; box 3 possibly a lot (D2) | open |
| M9 | Yearly returns are spread evenly over 12 months (no swings within a year). | `monthly_growth` | Small | accepted |
| M10 | Only interest-bearing loan + collegegeldkrediet. No basisbeurs or aanvullende beurs, and graduating is assumed. | `config.py` | Part of the question (D4) not modelled yet | open |
| M11 | DUO amounts stay fixed in euros during your studies (no yearly indexation). | `loan_monthly` | Small | accepted |
| M12 | DUO payments come out of the account; if it is empty, from your own pocket, counted with savings interest. Nobody sells in panic or spends the money. | `lifecycle.py` | Behaviour is idealised | accepted |
| M14 | Partner income = 1.0 × your own, with the same luck (`partner_income_ratio`). Not from data. | `partner_income_ratio` | At 24 h: ratio 1.0 → write-off €1.8k, ratio 0.5 → €3.2k | open |
| M15 | Once a partner, always a partner: breakups, divorce and new partners are not modelled. The share at age X comes from 2025 (cross-section), like L3. | `make_partner_flags` | Unknown | open |
| M16 | Partner status is taken in the peiljaar (2 years earlier), the same year as the income. DUO uses the current partner with the income of the peiljaar. | `lifecycle.py` | Small timing difference | accepted |
| M17 | Income at 35 rests on 1% real wage growth per year from 2024 (wage growth 3% − inflation 2%) on top of the CBS career profile. A full-time graduate then earns ~€80k at 32–35 in today's euros (the CBS 10-year point is €65k in 2024 euros). With a partner earning the same, median household income at 35 is ~€148k. | `wage_growth`, `inflation` | Optimistic; it makes the write-off rare | open |
| M18 | Partner's own DUO debt: the art. 6.14 split is modelled (verified). Assumed: the partner's debt and statutory amount equal yours, and the share of partners with a debt is a parameter (`partner_debt_share`, default 0, no official figure found). At 24 h the write-off at 35 is €1.8k with 0%, €2.5k with 50% and €3.3k with 100%; at 36 h it hardly matters (€83–124). | `partner_debt_share`, `my_draagkracht` | Medium for part-timers | open |
| M19 | The default borrows the maximum loan AND the maximum collegegeldkrediet (€540/month). In 2025 only ~10% of hbo students used collegegeldkrediet (DUO). The default is a 'borrows everything' student, not a typical one. | `loan_monthly`, `tuition_credit_monthly` | Results scale with the amount borrowed | open |
| M13 | Medians of the debt parts don't add up; means do. | `summarize_debt_at_age` | Read the means when checking the split | accepted |
