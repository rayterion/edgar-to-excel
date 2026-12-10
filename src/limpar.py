"""Clean the collected data and prepare it for the Excel spreadsheet.

Pure functions: SEC JSON in, pandas DataFrame out. No network, no files.
"""
import pandas as pd

# Companies use different tags for revenue. When one filing has several,
# the first tag in this list wins.
REVENUE_TAGS = [
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "Revenues",
    "SalesRevenueNet",
]
# Column name -> (tags to read, is it a total over the year?)
# Revenue and net income cover a year; assets and liabilities are one date.
METRICS = {
    "Revenue": (REVENUE_TAGS, True),
    "Net income": (["NetIncomeLoss"], True),
    "Total assets": (["Assets"], False),
    "Total liabilities": (["Liabilities"], False),
}
YEARS = 5
ANNUAL_FORMS = ["10-K", "10-K/A"]
COLUMNS = ["tag", "rank", "start", "end", "val", "form", "filed", "accn"]
MIN_DAYS, MAX_DAYS = 350, 380  # a fiscal year of 52 or 53 weeks is 364 or 371 days


def facts_to_frame(facts: dict, tags: list[str]) -> pd.DataFrame:
    """One row per value the company reported in USD under any of these tags."""
    us_gaap = facts.get("facts", {}).get("us-gaap", {})
    rows = []
    for rank, tag in enumerate(tags):
        for entry in us_gaap.get(tag, {}).get("units", {}).get("USD", []):
            rows.append({**entry, "tag": tag, "rank": rank})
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
    # Latest filing wins; inside one filing, the tag with the best rank (0) wins.
    df = df.sort_values(["filed", "rank"], ascending=[True, False])
    df = df.drop_duplicates("year", keep="last")
    return df.set_index("year").sort_index()


def annual_table(facts: dict, years: int = YEARS) -> pd.DataFrame:
    """The last few fiscal years of one company, one column per metric."""
    columns = {}
    for name, (tags, over_a_year) in METRICS.items():
        columns[name] = annual_values(facts, tags, over_a_year)["val"]
    table = pd.DataFrame(columns).astype("float64").sort_index()
    table["Net margin"] = table["Net income"] / table["Revenue"]
    table.index.name = "Fiscal year"
    return table.tail(years)


def summary_table(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per company: its latest fiscal year."""
    rows = []
    for ticker, table in tables.items():
        if table.empty:
            continue
        latest = table.iloc[-1]
        rows.append({"Ticker": ticker, "Fiscal year": latest.name, **latest.to_dict()})
    return pd.DataFrame(rows).set_index("Ticker")


def latest_source(facts: dict, metric: str) -> dict:
    """The latest value of one metric and the filing it came from (or None)."""
    tags, over_a_year = METRICS[metric]
    values = annual_values(facts, tags, over_a_year)
    if values.empty:
        return None
    row = values.iloc[-1]
    return {"year": int(row.name), "value": int(row["val"]), "tag": row["tag"],
            "form": row["form"], "filed": row["filed"], "accn": row["accn"]}
