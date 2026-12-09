from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RETURNS_FILE = PROJECT_ROOT / "data" / "histretSP.xls"


def load_returns(path: Path = RETURNS_FILE) -> pd.DataFrame:
    """Load Damodaran's annual S&P 500 returns.

    Returns a DataFrame with Year as index and one column "SP500"
    containing the annual return as a fraction (0.4381 = 43.81%).
    """
    returns = pd.read_excel(
        path,
        sheet_name="Returns by year",
        header=19,
        usecols=[0, 1],
        names=["Year", "SP500"],
    )
    returns["Year"] = pd.to_numeric(returns["Year"], errors="coerce")  # text rows -> NaN
    returns = returns.dropna(subset=["Year"])                          # drop the summary rows
    returns["Year"] = returns["Year"].astype(int)                      # 1928.0 -> 1928
    return returns.set_index("Year")                                   # look up by year