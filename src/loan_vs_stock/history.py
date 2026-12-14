"""Historical inputs from the Jordà-Schularick-Taylor (JST) Macrohistory Database, in euros.

The output is one DataFrame indexed by year with, per year:
  - `nl_rate`:          Dutch long government bond yield (fraction). Proxy for the 5-year yield
                        that sets the DUO rate (DECISIONS.md D1).
  - `nl_inflation`:     Dutch CPI inflation (fraction).
  - one column per asset: nominal total return in EUR (fraction), e.g. `world_dev_eur`.

Before 1999 there was no euro. JST quotes the Dutch exchange rate in guilders per USD and keeps
that unit after 1999 (EUR/USD x 2.20371, the fixed conversion rate). A return measured in guilders
is therefore exactly the return in euros, so the guilder works as a synthetic euro for 1870-1998.

Adding an asset = adding one entry to ASSETS (or one column to the DataFrame). Nothing else changes.
"""

from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
JST_FILE = PROJECT_ROOT / "data" / "raw" / "JSTdatasetR6.xlsx"

HOME_COUNTRY = "Netherlands"  # the euro / guilder is our home currency
EUROPE = [
    "Belgium", "Denmark", "Finland", "France", "Germany", "Ireland", "Italy",
    "Netherlands", "Norway", "Portugal", "Spain", "Sweden", "Switzerland", "UK",
]  # fmt: skip

# asset name -> list of countries in it (weighted by last year's GDP in USD)
ASSETS = {
    "nl_eq_eur": ["Netherlands"],
    "us_eq_eur": ["USA"],
    "europe_eq_eur": EUROPE,
    "world_dev_eq_eur": None,  # None = every country in the data (17-18 developed markets)
}


def load_jst(path: Path = JST_FILE) -> pd.DataFrame:
    """Read the raw JST file. Long format: one row per (country, year)."""
    if not path.exists():
        raise FileNotFoundError(
            f"{path} is missing. Run `uv run python scripts/download_jst.py` "
            "or download it by hand (see data/SOURCES.md)."
        )
    return pd.read_excel(path)


def return_in_home_currency(
    local_return: np.ndarray | pd.Series,
    local_per_usd: np.ndarray | pd.Series,
    home_per_usd: np.ndarray | pd.Series,
) -> np.ndarray | pd.Series:
    """Convert a return in a foreign currency to a return in the home currency.

    All three inputs are per year, the exchange rates as levels (units per USD).
    home_per_local = home_per_usd / local_per_usd. If that rises 10%, every unit of
    the foreign currency buys 10% more euros, so:
        r_home = (1 + r_local) * (home_per_local_t / home_per_local_{t-1}) - 1

    Example: US stocks +10% in USD, euros per dollar 0.90 -> 0.99 (+10%):
        (1.10) * (1.10) - 1 = 0.21  -> +21% for a euro investor.
    The first year has no previous exchange rate, so it comes out as NaN.
    """
    home_per_local = pd.Series(np.asarray(home_per_usd) / np.asarray(local_per_usd))
    fx_change = home_per_local / home_per_local.shift(1) - 1
    result = (1 + np.asarray(local_return)) * (1 + fx_change.to_numpy()) - 1
    if isinstance(local_return, pd.Series):
        return pd.Series(result, index=local_return.index)
    return result


def _country_returns_in_eur(jst: pd.DataFrame) -> pd.DataFrame:
    """Equity total return in EUR per country: rows = year, columns = country."""
    home_fx = jst[jst["country"] == HOME_COUNTRY].set_index("year")["xrusd"]
    columns = {}
    for country, rows in jst.groupby("country"):
        rows = rows.set_index("year").sort_index()
        columns[country] = return_in_home_currency(
            rows["eq_tr"], rows["xrusd"], home_fx.reindex(rows.index)
        )
    return pd.DataFrame(columns)


def _gdp_weights_usd(jst: pd.DataFrame) -> pd.DataFrame:
    """Each country's share of GDP (in USD) in the PREVIOUS year.

    Using last year's GDP avoids look-ahead: at the start of a year you only know last year's sizes.
    GDP weights stand in for market-cap weights, which JST doesn't have.
    """
    gdp_usd = jst.assign(gdp_usd=jst["gdp"] / jst["xrusd"]).pivot(
        index="year", columns="country", values="gdp_usd"
    )
    return gdp_usd.shift(1)


def _weighted_return(
    returns: pd.DataFrame, weights: pd.DataFrame, countries: list[str]
) -> pd.Series:
    """GDP-weighted average return over the countries that have data in that year."""
    r = returns[countries]
    w = weights[countries].where(r.notna())  # a country without a return gets no weight
    return (r * w).sum(axis=1, min_count=1) / w.sum(axis=1, min_count=1)


def build_history(
    jst: pd.DataFrame, start_year: int, end_year: int, assets: dict = ASSETS
) -> pd.DataFrame:
    """One row per year: Dutch rate, Dutch inflation and every asset's EUR return.

    Years with a missing value in any column are dropped, so every row is a complete
    (rate, returns) pair that the bootstrap can draw as a whole.
    """
    home = jst[jst["country"] == HOME_COUNTRY].set_index("year").sort_index()
    country_returns = _country_returns_in_eur(jst)
    weights = _gdp_weights_usd(jst)
    all_countries = list(country_returns.columns)

    history = pd.DataFrame(index=home.index)
    history["nl_rate"] = home["ltrate"] / 100  # JST gives percent
    history["nl_inflation"] = home["cpi"] / home["cpi"].shift(1) - 1
    for name, countries in assets.items():
        members = countries if countries is not None else all_countries
        history[name] = _weighted_return(country_returns, weights, members)

    history = history.loc[start_year:end_year].dropna()
    history.index.name = "year"
    return history


def excess_returns(history: pd.DataFrame) -> pd.DataFrame:
    """Asset returns minus that same year's Dutch rate: the premium the strategy earns."""
    asset_columns = [c for c in history.columns if c.endswith("_eur")]
    return history[asset_columns].sub(history["nl_rate"], axis=0)
