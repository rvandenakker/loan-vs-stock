# Sources

Every data series and every rule the model uses. Rules are only used once checked on an official source.

## Data series

| Name | URL | Downloaded | What it is | Status |
|---|---|---|---|---|
| Damodaran, Historical returns on stocks, bonds and bills (`histretSP.xls`) | https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/histret.html | 2026-12 (Levels 1–4) | S&P 500 annual total return (incl. dividends), nominal, USD, 1928–2025 | In use (currently `data/histretSP.xls`; should move to `data/raw/`) |
| Jordà-Schularick-Taylor Macrohistory Database, release R6 | https://www.macrohistory.net/database/ | 2026-12-14, downloaded by hand to `data/raw/JSTdatasetR6.xlsx` (sha256 c1bb91fe…) | 18 countries incl. NL, 1870–2020, annual: `eq_tr` (equity total return, nominal, local currency), `ltrate` (long gov. bond yield), `bond_tr`, `bill_rate`, `cpi`, `xrusd` (local currency per USD), `housing_tr`. Licence CC BY-NC-SA 4.0; cite Jordà, Knoll, Kuvshinov, Schularick & Taylor (2019), QJE 134(3) | Provisional default (DECISIONS.md P1) |
| CBS 83815NED, Uitstromers ho werkzaam als werknemers; uurloon na verlaten onderwijs | https://opendata.cbs.nl/ODataApi/odata/83815NED | 2026-12-14, `scripts/download_cbs_wages.py` → `data/raw/cbs_83815NED_hbo_bachelor.csv` | Median gross hourly wage (EUR, nominal) of full-time higher-education leavers working as employees, 0–5 and 10 years after leaving; cohorts 2006/07–2023/24. Filtered: hbo-bachelor, men+women, all sectors, every study field. Holiday pay inclusion not stated. Licence CC BY 4.0 | In use (D7) |
| CBS 86411NED, Huishoudens; personen naar geslacht, leeftijd en regio, 1 januari | https://opendata.cbs.nl/ODataApi/odata/86411NED | 2026-12-14, `scripts/download_cbs_partners.py` → `data/raw/cbs_86411NED_couples_2025.csv` | Persons by year of age, NL, 1 January 2025: all persons and persons living as a couple (married, registered, unmarried). Share = couples / all. Licence CC BY 4.0 | In use (D10) |

## DUO rules and amounts (checked 2026-12-14)

| Fact | Value | Source |
|---|---|---|
| Basisbeurs hbo/wo, Sep–Dec 2026 | €130.21 at home / €324.52 away, per month | https://duo.nl/particulier/studiefinanciering/bedragen.jsp |
| Aanvullende beurs max hbo/wo 2026 | €491.08 per month; full amount if parents' joint income (2024) < €41,500.60 | https://duo.nl/particulier/aanvullende-beurs-studiefinanciering/hoeveel-is-het.jsp |
| Rentedragende lening max, Sep–Dec 2026 | €315.17 per month (higher if you get less aanvullende beurs) | https://duo.nl/particulier/studiefinanciering/bedragen.jsp |
| Collegegeldkrediet max, Sep–Dec 2026 | €224.50 per month (€1,122.50 with instellingscollegegeld) | same |
| Leenfase | Programme of 4 years or shorter: 7 years of studiefinanciering, last 3 years loan only; loan max in leenfase €1,213.95 per month (Sep–Dec 2026) plus collegegeldkrediet | same |
| 2027 amounts (Jan–Aug) | Basisbeurs €134.45 / €335.10; aanvullende beurs €507.10; lening €325.44; collegegeldkrediet €224.50; leenfase lening €1,253.52 | same |
| Prestatiebeurs becomes a gift | Basisbeurs, aanvullende beurs and travel product become a gift if you graduate within 10 years; hbo bachelor = 4 years of beurs. Loan and collegegeldkrediet are always repaid | https://duo.nl/particulier/studiefinanciering/gift-of-terugbetalen.jsp |
| Draagkracht income | Joint income (you + partner) from 2 years earlier (peiljaar); the **verzamelinkomen** if you file a tax return, otherwise taxable wages. You pay the lower of draagkracht and the wettelijk maandbedrag; recalculated each year | https://duo.nl/particulier/studieschuld-terugbetalen/uw-inkomen.jsp, https://duo.nl/particulier/studieschuld-terugbetalen/berekening-maandbedrag.jsp |
| SF35 draagkracht 2027 | 4% of income above the exemption; exemption single €28,405.73 (= minimum wage), partner/single parent €40,620.19 (143%) | berekening-maandbedrag.jsp (page extraction partly garbled; row mapping to re-check) |
| Write-off | Debt left after the repayment period (35 years for SF35) is written off | berekening-maandbedrag.jsp |

| Rate fixing | Rate changes every calendar year while studying; fixed for 5 years from the start of the aanloopfase (January after the last month of studiefinanciering), then reset | https://duo.nl/particulier/studieschuld-terugbetalen/terugbetalingsregels.jsp, https://duo.nl/particulier/studieschuld-terugbetalen/rente.jsp |
| Aflosfase start and length | Starts 2 years after the right to studiefinanciering stops; maximum 35 years | terugbetalingsregels.jsp |
| Write-off | Remaining debt after the aflosfase is written off automatically | https://duo.nl/particulier/minder-of-niets-aflossen/kwijtschelding.jsp |
| Both partners are debtors | WSF 2000 art. 6.14 lid 1: (a) the exemption is applied once to the joint income; (b) the joint draagkracht is split in proportion to each partner's own income; (c) each uses their part for their own installment first, leftover goes to the partner who falls short | https://wetten.overheid.nl/BWBR0011453/ (art. 6.14; text pasted by Reinier on 2026-12-14, the site blocks automated reading) |
| Use of studiefinanciering, hbo 2025 (unique persons × 1,000) | Total 430; collegegeldkrediet 43 (~10%); aanvullende beurs 188 (~44%). The 'Leenstelsel' / 'Herinvoering basisbeurs' rows count students WITH studiefinanciering, not students who borrow: the share taking the rentedragende lening is not in this table | DUO, Studiefinanciering in cijfers (table 'hbo (unieke personen x 1.000)', 2022–2025), screenshot supplied by Reinier 2026-12-14 |

### Not yet verified
- When the wettelijk maandbedrag is recomputed (model assumes: at every 5-year rate reset).
- Jokerjaren (years you can skip paying) under SF35: not on the pages read; not modelled.
- Whether box 3 income counts in the verzamelinkomen for DUO. In tax law the verzamelinkomen is box 1 + 2 + 3, but the DUO pages don't say so explicitly.
- Box 3 2026 parameters. Secondary sources only (SRA, Rabobank): tax-free allowance €59,357, rate 36%, debt threshold €3,800, deemed return on other assets possibly 7.78%, conflicting reports. The actual-return system from 2028 passed the Tweede Kamer on 2026-02-12; Eerste Kamer still pending. Needs belastingdienst.nl.
