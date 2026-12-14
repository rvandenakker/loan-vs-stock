"""Download CBS table 83815NED: hourly wage of higher-education leavers working as employees.

We keep hbo-bachelor graduates, all sectors, men and women together, every study field,
every 'peilmoment' (0, 1, 2, 3, 4, 5 and 10 years after leaving) and every cohort.
Saved as-is to data/raw/cbs_83815NED_hbo_bachelor.csv. Licence CC BY 4.0, source CBS.

Run with: uv run python scripts/download_cbs_wages.py
"""

import json
from pathlib import Path
from urllib.request import urlopen

import pandas as pd

TABLE = "https://opendata.cbs.nl/ODataApi/odata/83815NED"
TARGET = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "raw"
    / "cbs_83815NED_hbo_bachelor.csv"
)

FILTER = (
    "Geslacht eq 'T001038' and UitstromersHoMetEnZonderDiploma eq 'A043049' "
    "and BedrijfstakkenSBI2008 eq 'T001081'"
)  # total of men and women, hbo-bachelor, all sectors


def get(path: str) -> list[dict]:
    url = f"{TABLE}/{path}"
    with urlopen(url.replace(" ", "%20").replace("'", "%27")) as response:
        return json.load(response)["value"]


def labels(dimension: str) -> dict[str, str]:
    """CBS codes -> readable titles, e.g. 'A029078' -> '1 jaar na verlaten onderwijs'."""
    return {row["Key"]: row["Title"] for row in get(f"{dimension}?$format=json")}


def main() -> None:
    if TARGET.exists():
        print(f"Already there: {TARGET}")  # raw files are never overwritten
        return
    rows = pd.DataFrame(get(f"TypedDataSet?$format=json&$filter={FILTER}"))
    for dimension in ["Studierichting", "Peilmoment", "Perioden"]:
        rows[f"{dimension}_label"] = rows[dimension].str.strip().map(labels(dimension))
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    rows.to_csv(TARGET, index=False)
    print(f"Saved {len(rows)} rows to {TARGET}")


if __name__ == "__main__":
    main()
