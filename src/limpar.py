"""Clean the collected data and prepare it for the Excel spreadsheet.

Pure functions: SEC JSON in, pandas DataFrame out. No network, no files.
"""
import pandas as pd

ANNUAL_FORMS = ["10-K", "10-K/A"]
COLUMNS = ["tag", "start", "end", "val", "form", "filed", "accn"]
MIN_DAYS, MAX_DAYS = 350, 380  # a fiscal year of 52 or 53 weeks is 364 or 371 days


def facts_to_frame(facts: dict, tags: list[str]) -> pd.DataFrame:
    """One row per value the company reported in USD under any of these tags."""
    us_gaap = facts.get("facts", {}).get("us-gaap", {})
    rows = []
    for tag in tags:
        for entry in us_gaap.get(tag, {}).get("units", {}).get("USD", []):
            rows.append({**entry, "tag": tag})
    df = pd.DataFrame(rows, columns=COLUMNS)
    df["start"] = pd.to_datetime(df["start"])  # balance sheet values have no start
    df["end"] = pd.to_datetime(df["end"])
    return df


def annual_values(facts: dict, tags: list[str], over_a_year: bool) -> pd.DataFrame:
    """One row per fiscal year, with the value and the filing it came from."""
    df = facts_to_frame(facts, tags)
    df = df[df["form"].isin(ANNUAL_FORMS)]
    if over_a_year:
        days = (df["end"] - df["start"]).dt.days
        df = df[days.between(MIN_DAYS, MAX_DAYS)]
    df = df.assign(year=df["end"].dt.year)
    df = df.sort_values("filed").drop_duplicates("year", keep="last")
    return df.set_index("year").sort_index()
