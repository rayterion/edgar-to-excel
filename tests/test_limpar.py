import math

import limpar
from conftest import load_fixture


def test_balance_sheet_value_comes_from_annual_reports_only():
    facts = load_fixture("assets_10k_and_10q.json")
    assets = limpar.annual_values(facts, ["Assets"], over_a_year=False)
    assert assets["val"].to_dict() == {2022: 900, 2023: 1000}


def test_annual_values_keep_the_filing_they_came_from():
    facts = load_fixture("assets_10k_and_10q.json")
    latest = limpar.annual_values(facts, ["Assets"], over_a_year=False).loc[2023]
    assert latest["accn"] == "0000001234-24-000001"
    assert latest["form"] == "10-K"
    assert latest["filed"] == "2024-02-20"


def test_unknown_tag_gives_empty_result():
    facts = load_fixture("assets_10k_and_10q.json")
    assert limpar.annual_values(facts, ["Liabilities"], over_a_year=False).empty


def test_year_comes_from_the_end_date_not_from_fy():
    # Both values sit in the FY2023 filing; the first is last year's comparison.
    facts = load_fixture("fy_is_the_filing_year.json")
    assets = limpar.annual_values(facts, ["Assets"], over_a_year=False)
    assert assets["val"].to_dict() == {2022: 900, 2023: 1000}


def test_same_period_in_several_filings_keeps_the_latest_filed():
    # 900 (Feb 2023), amended to 910 (May 2023), restated to 925 (Feb 2024).
    facts = load_fixture("restated_value.json")
    assets = limpar.annual_values(facts, ["Assets"], over_a_year=False)
    assert len(assets) == 1
    assert assets.loc[2022, "val"] == 925
    assert assets.loc[2022, "filed"] == "2024-02-20"


def test_quarter_reported_inside_a_10k_is_ignored():
    # The 10-K for 2023 carries the full year (120) and the fourth quarter (35).
    facts = load_fixture("quarter_inside_10k.json")
    income = limpar.annual_values(facts, ["NetIncomeLoss"], over_a_year=True)
    assert income.loc[2023, "val"] == 120


def test_53_week_fiscal_year_still_counts_as_a_year():
    facts = load_fixture("quarter_inside_10k.json")
    income = limpar.annual_values(facts, ["NetIncomeLoss"], over_a_year=True)
    assert income.loc[2022, "val"] == 100


def test_revenue_combines_the_different_tags_by_period():
    facts = load_fixture("revenue_tags.json")
    revenue = limpar.annual_values(facts, limpar.REVENUE_TAGS, over_a_year=True)
    assert revenue["val"].to_dict() == {2017: 500, 2018: 600, 2019: 700, 2020: 800}


def test_revenue_records_which_tag_was_used():
    facts = load_fixture("revenue_tags.json")
    revenue = limpar.annual_values(facts, limpar.REVENUE_TAGS, over_a_year=True)
    assert revenue.loc[2017, "tag"] == "SalesRevenueNet"
    assert revenue.loc[2020, "tag"] == "RevenueFromContractWithCustomerExcludingAssessedTax"


def test_two_tags_for_the_same_period_in_one_filing_pick_the_first_tag():
    # 2019 appears as Revenues (777) and as RevenueFromContract... (700),
    # both in the same filing. The order of REVENUE_TAGS decides.
    facts = load_fixture("revenue_tags.json")
    first_tag = limpar.REVENUE_TAGS[0]
    revenue = limpar.annual_values(facts, limpar.REVENUE_TAGS, over_a_year=True)
    assert revenue.loc[2019, "tag"] == first_tag
    reordered = limpar.annual_values(facts, ["Revenues", first_tag], over_a_year=True)
    assert reordered.loc[2019, "val"] == 777
