"""Clean the collected data and prepare it for the Excel spreadsheet.

Pure functions: SEC JSON in, pandas DataFrame out. No network, no files.
"""
import pandas as pd

ANNUAL_FORMS = ["10-K", "10-K/A"]
COLUMNS = ["tag", "start", "end", "val", "form", "filed", "accn"]


def facts_to_frame(facts: dict, tags: list[str]) -> pd.DataFrame:
    """One row per value the company reported in USD under any of these tags."""
    us_gaap = facts.get("facts", {}).get("us-gaap", {})
    rows = []
    for tag in tags:
        for entry in us_gaap.get(tag, {}).get("units", {}).get("USD", []):
            rows.append({**entry, "tag": tag})
    return pd.DataFrame(rows, columns=COLUMNS)


def annual_values(facts: dict, tags: list[str], over_a_year: bool) -> pd.DataFrame:
    """One row per fiscal year, with the value and the filing it came from."""
    df = facts_to_frame(facts, tags)
    df = df[df["form"].isin(ANNUAL_FORMS)]
    df = df.assign(year=pd.to_datetime(df["end"]).dt.year)
    df = df.sort_values("filed").drop_duplicates("year", keep="last")
    return df.set_index("year").sort_index()
