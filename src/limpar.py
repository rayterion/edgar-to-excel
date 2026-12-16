"""Clean the collected data and prepare it for the Excel spreadsheet.

Pure functions: SEC JSON in, pandas DataFrame out. No network, no files.
"""
import pandas as pd

# Companies use different tags for revenue. When one filing has several,
# the first tag in this list wins. "Revenues" is the total; "RevenueFromContract..."
# can be only part of it (Walmart leaves membership and other income out).
REVENUE_TAGS = [
    "Revenues",
    "RevenueFromContractWithCustomerExcludingAssessedTax",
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
# Used to work out total liabilities for companies that do not report them.
BOTH_SIDES_TAG = "LiabilitiesAndStockholdersEquity"
# Whole equity (with noncontrolling interest) first; the parent's share otherwise.
EQUITY_TAGS = [
    "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
    "StockholdersEquity",
]
# Temporary equity is neither a liability nor part of equity: one total, or its parts.
TEMPORARY_EQUITY_TAG = (
    "TemporaryEquityCarryingAmountIncludingPortionAttributableToNoncontrollingInterests")
TEMPORARY_EQUITY_PART_TAGS = [
    "TemporaryEquityCarryingAmountAttributableToParent",
    "RedeemableNoncontrollingInterestEquityCarryingAmount",
]
YEARS = 5
ANNUAL_FORMS = ["10-K", "10-K/A"]
COLUMNS = ["tag", "rank", "start", "end", "val", "form", "filed", "accn", "fy"]
MIN_DAYS, MAX_DAYS = 350, 380  # a fiscal year of 52 or 53 weeks is 364 or 371 days
# Totals every 10-K reports for its own year; they show which period a filing is about.
STATEMENT_TAGS = ["Assets", BOTH_SIDES_TAG, "NetIncomeLoss", *REVENUE_TAGS]
# A 52/53-week year can end in the first days of January; it belongs to the year before.
ONE_WEEK = pd.Timedelta(days=7)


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


def calendar_years(ends) -> pd.Index:
    """The calendar year each of these period end dates belongs to."""
    return pd.DatetimeIndex(ends - ONE_WEEK).year


def fiscal_year_offset(facts: dict) -> int:
    """How the company names fiscal years: 0 by the year they end in, -1 by the one before.

    Each 10-K says which fiscal year it is about ("fy"). Filers sometimes mistype
    it, so the answer that most 10-Ks agree on is used.
    """
    df = facts_to_frame(facts, STATEMENT_TAGS)
    df = df[df["form"].isin(ANNUAL_FORMS)]
    # A filing's own period is its latest one; the earlier ones are comparisons.
    own = df.sort_values("end").groupby("accn").tail(1)
    own = own.sort_values("filed").drop_duplicates("end")  # originals, not amendments
    own = own.sort_values("end", ascending=False)
    offsets = pd.to_numeric(own["fy"]) - calendar_years(own["end"])  # NaN without fy
    offsets = [int(offset) for offset in offsets if offset in (0, -1)]
    # Newest first, so that the newest filing wins a tie.
    return max(offsets, key=offsets.count, default=0)


def annual_values(facts: dict, tags: list[str], over_a_year: bool) -> pd.DataFrame:
    """One row per fiscal year, with the value and the filing it came from."""
    df = facts_to_frame(facts, tags)
    df = df[df["form"].isin(ANNUAL_FORMS)]
    if over_a_year:
        days = (df["end"] - df["start"]).dt.days
        df = df[days.between(MIN_DAYS, MAX_DAYS)]
    df = df.assign(year=calendar_years(df["end"]) + fiscal_year_offset(facts))
    # Latest filing wins; inside one filing, the tag with the best rank (0) wins.
    df = df.sort_values(["filed", "rank"], ascending=[True, False])
    df = df.drop_duplicates("year", keep="last")
    return df.set_index("year").sort_index()


def balances(facts: dict, tag: str) -> pd.Series:
    """One balance sheet tag's year-end values, indexed by the exact date."""
    values = annual_values(facts, [tag], over_a_year=False)
    return values.set_index("end")["val"].astype("float64")


def derived_liabilities(facts: dict) -> pd.Series:
    """Liabilities by fiscal year: both sides minus equity and temporary equity.

    Only values dated the same day are combined.
    """
    both_sides = balances(facts, BOTH_SIDES_TAG)
    whole, parent = (balances(facts, tag) for tag in EQUITY_TAGS)
    equity = whole.combine_first(parent)
    to_parent, redeemable = (balances(facts, tag) for tag in TEMPORARY_EQUITY_PART_TAGS)
    temporary = balances(facts, TEMPORARY_EQUITY_TAG).combine_first(
        to_parent.add(redeemable, fill_value=0))
    derived = (both_sides
               - equity.reindex(both_sides.index)
               - temporary.reindex(both_sides.index, fill_value=0))
    derived.index = calendar_years(derived.index) + fiscal_year_offset(facts)
    return derived.dropna()


def annual_table(facts: dict, years: int = YEARS) -> pd.DataFrame:
    """The last few fiscal years of one company, one column per metric."""
    columns = {}
    for name, (tags, over_a_year) in METRICS.items():
        columns[name] = annual_values(facts, tags, over_a_year)["val"]
    table = pd.DataFrame(columns).astype("float64").sort_index()
    reported = table["Total liabilities"]
    table["Total liabilities"] = reported.fillna(derived_liabilities(facts).reindex(table.index))
    source = pd.Series(None, index=table.index, dtype="object")
    source[table["Total liabilities"].notna()] = "derived"
    source[reported.notna()] = "reported"
    table.insert(table.columns.get_loc("Total liabilities") + 1, "Liabilities source", source)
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
