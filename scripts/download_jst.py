"""Download the Jordà-Schularick-Taylor Macrohistory Database (release R6) into data/raw/.

Licence: CC BY-NC-SA 4.0. Cite Jordà, Knoll, Kuvshinov, Schularick & Taylor (2019),
"The Rate of Return on Everything, 1870-2015", QJE 134(3). See data/SOURCES.md.

Run with: uv run python scripts/download_jst.py
If the site refuses the download, get the Excel file by hand from
https://www.macrohistory.net/database/ and save it as data/raw/JSTdatasetR6.xlsx.
"""

from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlretrieve

URL = "https://www.macrohistory.net/app/download/9834512569/JSTdatasetR6.xlsx"
TARGET = Path(__file__).resolve().parents[1] / "data" / "raw" / "JSTdatasetR6.xlsx"


def main() -> None:
    if TARGET.exists():
        # raw files are never overwritten, so a rerun can't silently change the data
        print(f"Already there: {TARGET}")
        return
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    try:
        urlretrieve(URL, TARGET)
    except HTTPError as error:
        print(
            f"Download refused ({error.code}). Save the file by hand, see the docstring."
        )
        return
    print(f"Saved {TARGET} ({TARGET.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
