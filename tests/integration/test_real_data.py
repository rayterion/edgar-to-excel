"""The cleaning rules checked against real company data.

Expected numbers are from the companies' 10-K statements, in USD millions.
"""
import pandas as pd
import pytest

import limpar
from real_data import COMPANIES

MILLION = 1_000_000


def table_of(facts):
    return limpar.annual_table(facts, years=20)


@pytest.mark.parametrize("ticker", COMPANIES)
def test_five_complete_consecutive_years(facts_of, ticker):
    table = limpar.annual_table(facts_of(ticker))
    years = list(table.index)
    assert years == list(range(years[0], years[0] + 5))
    complete = ["Revenue", "Net income", "Total assets", "Total liabilities"]
    assert not table[complete].isna().any().any()


@pytest.mark.parametrize("ticker, year, net_income", [
    ("AAPL", 2024, 93_736),
    ("MSFT", 2024, 88_136),
    ("KO", 2024, 10_631),
    ("WMT", 2025, 19_436),
    ("HD", 2024, 14_806),  # the year ended February 2, 2025
])
def test_net_income_matches_the_10k(facts_of, ticker, year, net_income):
    assert table_of(facts_of(ticker)).loc[year, "Net income"] == net_income * MILLION


@pytest.mark.parametrize("ticker, year, total_revenue", [
    ("AAPL", 2024, 391_035),
    ("MSFT", 2024, 245_122),
    ("KO", 2024, 47_061),
    ("WMT", 2025, 680_985),  # total, including membership and other income
    ("HD", 2024, 159_514),
])
def test_revenue_is_the_total_on_the_10k(facts_of, ticker, year, total_revenue):
    assert table_of(facts_of(ticker)).loc[year, "Revenue"] == total_revenue * MILLION


@pytest.mark.parametrize("ticker", COMPANIES)
def test_no_other_revenue_tag_in_the_same_filing_is_larger(facts_of, ticker):
    """A larger one would mean we picked only part of the revenue."""
    facts = facts_of(ticker)
    every = limpar.facts_to_frame(facts, limpar.REVENUE_TAGS)
    every = every[(every["end"] - every["start"]).dt.days.between(
        limpar.MIN_DAYS, limpar.MAX_DAYS)]
    chosen = limpar.annual_values(facts, limpar.REVENUE_TAGS, over_a_year=True).tail(5)
    for year, row in chosen.iterrows():
        same = every[(every["accn"] == row["accn"]) & (every["end"] == row["end"])]
        assert row["val"] == same["val"].max(), f"{ticker} {year}: {same[['tag', 'val']]}"


@pytest.mark.parametrize("ticker", ["AAPL", "MSFT", "HD"])
def test_the_formula_agrees_with_companies_that_do_report_liabilities(facts_of, ticker):
    facts = facts_of(ticker)
    reported = limpar.annual_values(facts, ["Liabilities"], over_a_year=False)["val"].tail(5)
    derived = limpar.derived_liabilities(facts).reindex(reported.index)
    pd.testing.assert_series_equal(derived, reported, check_dtype=False, check_names=False)


@pytest.mark.parametrize("ticker", ["AAPL", "MSFT", "HD"])
def test_reported_liabilities_are_labelled_reported(facts_of, ticker):
    table = limpar.annual_table(facts_of(ticker))
    assert set(table["Liabilities source"]) == {"reported"}


@pytest.mark.parametrize("ticker, year, balance_sheet_lines", [
    # current + long-term debt + other noncurrent + deferred income taxes
    ("KO", 2024, [25_249, 42_375, 4_084, 2_469]),
    # current + debt + operating leases + finance leases + deferred taxes and other
    ("WMT", 2025, [96_584, 33_401, 12_825, 5_923, 14_398]),
])
def test_derived_liabilities_equal_the_lines_of_the_balance_sheet(
        facts_of, ticker, year, balance_sheet_lines):
    row = table_of(facts_of(ticker)).loc[year]
    assert row["Total liabilities"] == sum(balance_sheet_lines) * MILLION
    assert row["Liabilities source"] == "derived"


@pytest.mark.parametrize("ticker, ended, fiscal_year", [
    ("AAPL", "2025-09-27", 2025),
    ("MSFT", "2025-06-30", 2025),
    ("WMT", "2025-01-31", 2025),  # named by the year it ends in
    ("CRM", "2025-01-31", 2025),
    ("HD", "2025-02-02", 2024),   # named by the year it starts in
    ("KR", "2025-02-01", 2024),   # its own 10-K is mistyped as 2025
    ("JNJ", "2023-01-01", 2022),  # ends in the first week of January
    ("JNJ", "2023-12-31", 2023),
])
def test_fiscal_year_is_the_companys_own_name(facts_of, ticker, ended, fiscal_year):
    values = limpar.annual_values(facts_of(ticker), ["Assets"], over_a_year=False)
    assert values.loc[fiscal_year, "end"] == pd.Timestamp(ended)
