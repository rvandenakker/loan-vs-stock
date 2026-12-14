"""Download CBS table 86411NED: persons in households by age, the Netherlands, 1 January 2025.

We keep, per year of age: all persons, and persons living as a couple ('samenwonende personen
in paren': married, registered partners or unmarried couples). Their ratio is the share with a partner.
Saved as-is to data/raw/cbs_86411NED_couples_2025.csv. Licence CC BY 4.0, source CBS.

Run with: uv run python scripts/download_cbs_partners.py
"""

import json
from pathlib import Path
from urllib.request import urlopen

import pandas as pd

TABLE = "https://opendata.cbs.nl/ODataApi/odata/86411NED"
TARGET = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "raw"
    / "cbs_86411NED_couples_2025.csv"
)

FILTER = (
    "Geslacht eq 'T001038' and RegioS eq 'NL01  ' and Perioden eq '2025JJ00' "
    "and (PositieInHuishouden eq 'T001105' or PositieInHuishouden eq '1015115')"
)  # men and women, the Netherlands (CBS pads the code with spaces), 2025, (all | couples)


def get(path: str) -> list[dict]:
    url = f"{TABLE}/{path}"
    with urlopen(url.replace(" ", "%20").replace("'", "%27")) as response:
        return json.load(response)["value"]


def labels(dimension: str) -> dict[str, str]:
    return {
        row["Key"].strip(): row["Title"] for row in get(f"{dimension}?$format=json")
    }


def main() -> None:
    if TARGET.exists():
        print(f"Already there: {TARGET}")  # raw files are never overwritten
        return
    rows = pd.DataFrame(get(f"TypedDataSet?$format=json&$filter={FILTER}"))
    for dimension in ["Leeftijd", "PositieInHuishouden"]:
        rows[f"{dimension}_label"] = rows[dimension].str.strip().map(labels(dimension))
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    rows.to_csv(TARGET, index=False)
    print(f"Saved {len(rows)} rows to {TARGET}")


if __name__ == "__main__":
    main()
